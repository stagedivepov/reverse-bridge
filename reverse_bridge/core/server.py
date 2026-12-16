"""Bounded newline-delimited JSON TCP server."""

import json
import logging
import socket
import socketserver
import threading
from typing import Any

from pydantic import ValidationError

from reverse_bridge.core.config import ServerConfig
from reverse_bridge.core.dispatcher import Dispatcher
from reverse_bridge.models.protocol import BridgeRequest, BridgeResponse

logger = logging.getLogger("reverse_bridge")


class _ThreadingServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 16


class BridgeServer:
    """Lifecycle wrapper around a loopback-first JSON TCP server."""

    def __init__(self, dispatcher: Dispatcher, config: ServerConfig | None = None) -> None:
        self.dispatcher = dispatcher
        self.config = config or ServerConfig()
        self._server: _ThreadingServer | None = None
        self._thread: threading.Thread | None = None

    @property
    def address(self) -> tuple[str, int] | None:
        if self._server is None:
            return None
        host, port = self._server.server_address[:2]
        return str(host), int(port)

    def start(self, *, background: bool = True) -> None:
        if self._server is not None:
            raise RuntimeError("server is already started")
        self.dispatcher.connect()
        owner = self

        class Handler(socketserver.StreamRequestHandler):
            def handle(self) -> None:
                self.request.settimeout(owner.config.request_timeout)
                raw = bytearray()
                try:
                    while len(raw) <= owner.config.max_request_bytes:
                        chunk = self.rfile.readline(owner.config.max_request_bytes + 1 - len(raw))
                        if not chunk:
                            break
                        raw.extend(chunk)
                        if raw.endswith(b"\n"):
                            break
                    response = owner._handle_line(bytes(raw))
                except (TimeoutError, socket.timeout):
                    response = Dispatcher.invalid(None, "Request timed out")
                except Exception:
                    logger.exception("Unexpected connection handling error")
                    response = Dispatcher.invalid(None, "Request could not be processed")
                try:
                    self.wfile.write(response.model_dump_json().encode("utf-8") + b"\n")
                except OSError:
                    logger.debug("Client disconnected before response was written")

        self._server = _ThreadingServer((self.config.host, self.config.port), Handler)
        self._server.request_queue_size = self.config.backlog
        if background:
            self._thread = threading.Thread(target=self._server.serve_forever, name="reverse-bridge", daemon=True)
            self._thread.start()
        else:
            self._server.serve_forever()

    def serve_forever(self) -> None:
        if self._server is None:
            self.start(background=False)
        elif self._server:
            self._server.serve_forever()

    def stop(self) -> None:
        if self._server is None:
            return
        server, self._server = self._server, None
        server.shutdown()
        server.server_close()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=self.config.request_timeout + 1)
        self._thread = None
        self.dispatcher.disconnect()

    def _handle_line(self, raw: bytes) -> BridgeResponse:
        if len(raw) > self.config.max_request_bytes:
            return Dispatcher.invalid(None, "Request exceeds the configured size limit")
        if not raw or not raw.strip():
            return Dispatcher.invalid(None, "Request body is empty")
        if not raw.endswith(b"\n"):
            return Dispatcher.invalid(None, "Request must end with a newline")
        try:
            decoded: Any = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return Dispatcher.invalid(None, "Request must contain valid UTF-8 JSON")
        request_id = decoded.get("id") if isinstance(decoded, dict) and isinstance(decoded.get("id"), str) else None
        try:
            request = BridgeRequest.model_validate(decoded)
        except ValidationError as exc:
            return Dispatcher.invalid(request_id, exc.errors(include_input=False)[0]["msg"])
        return self.dispatcher.dispatch(request)
