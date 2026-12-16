"""Command routing and adapter lifecycle management."""

from typing import Any

from reverse_bridge import __version__
from reverse_bridge.adapters.base import BaseAdapter
from reverse_bridge.models.protocol import BridgeRequest, BridgeResponse, BridgeError

COMMANDS = {"PING", "INFO", "STATUS", "VERSION", "FUNCTIONS", "FUNCTION_INFO", "DECOMP", "DISASM", "STRINGS", "XREF", "SEARCH"}


class Dispatcher:
    """Routes validated commands to named adapters."""

    def __init__(self, adapters: dict[str, BaseAdapter]) -> None:
        self.adapters = {key.casefold(): value for key, value in adapters.items()}

    def connect(self) -> None:
        for adapter in self.adapters.values():
            try:
                adapter.connect()
            except Exception:
                # An unavailable optional backend must not prevent server startup.
                continue

    def disconnect(self) -> None:
        for adapter in self.adapters.values():
            try:
                adapter.disconnect()
            except Exception:
                continue

    def dispatch(self, request: BridgeRequest) -> BridgeResponse:
        command = request.command.upper()
        if command not in COMMANDS:
            return self._error(request.id, "UNKNOWN_COMMAND", f"Unsupported command: {request.command}")
        adapter = self.adapters.get(request.target.casefold())
        if adapter is None:
            return self._error(request.id, "UNKNOWN_TARGET", f"Unsupported target: {request.target}")
        try:
            if command == "PING":
                return BridgeResponse(id=request.id, success=True, data={"status": "connected" if adapter.ping() else "unavailable"})
            if command == "STATUS":
                return BridgeResponse(id=request.id, success=True, data={"target": adapter.name, "available": adapter.ping()})
            if command == "VERSION":
                return BridgeResponse(id=request.id, success=True, data={"framework": __version__, "adapter": adapter.version})
            if command in {"FUNCTION_INFO", "DECOMP", "DISASM", "XREF"} and not request.params.get("address"):
                return self._error(request.id, "MISSING_PARAMETER", "Parameter 'address' is required")
            if command == "SEARCH" and not request.params.get("query"):
                return self._error(request.id, "MISSING_PARAMETER", "Parameter 'query' is required")
            return BridgeResponse(id=request.id, success=True, data=adapter.execute(command, request.params))
        except KeyError:
            return self._error(request.id, "UNKNOWN_COMMAND", f"Unsupported command: {request.command}")
        except TimeoutError:
            return self._error(request.id, "ADAPTER_TIMEOUT", "The adapter did not respond before the timeout")
        except ConnectionError as exc:
            return self._error(request.id, "ADAPTER_UNAVAILABLE", str(exc))
        except Exception:
            return self._error(request.id, "ADAPTER_ERROR", "The adapter failed while processing the request")

    @staticmethod
    def invalid(raw_id: str | None, message: str) -> BridgeResponse:
        return Dispatcher._error(raw_id, "INVALID_REQUEST", message)

    @staticmethod
    def _error(request_id: str | None, code: str, message: str) -> BridgeResponse:
        return BridgeResponse(id=request_id, success=False, error=BridgeError(code=code, message=message))
