"""Core protocol, dispatcher, and TCP lifecycle tests."""

import json
import socket

import pytest

from reverse_bridge.adapters.mock import MockAdapter
from reverse_bridge.core.config import ServerConfig
from reverse_bridge.core.dispatcher import Dispatcher
from reverse_bridge.core.server import BridgeServer
from reverse_bridge.models.protocol import BridgeRequest


def request(command="PING", target="mock", params=None, request_id="test-1"):
    return {"id": request_id, "command": command, "target": target, "params": params or {}}


def test_dispatcher_general_and_analysis_commands():
    adapter = MockAdapter()
    dispatcher = Dispatcher({"mock": adapter})
    dispatcher.connect()
    for command in ("PING", "STATUS", "VERSION", "INFO", "FUNCTIONS", "FUNCTION_INFO", "DECOMP", "DISASM", "STRINGS", "XREF", "SEARCH"):
        params = {"address": "0x401000", "query": "main"}
        result = dispatcher.dispatch(BridgeRequest(**request(command, params=params)))
        assert result.id == "test-1"
        assert result.success
    dispatcher.disconnect()
    assert not adapter.connected


def test_dispatcher_errors_are_structured():
    dispatcher = Dispatcher({"mock": MockAdapter()})
    dispatcher.connect()
    result = dispatcher.dispatch(BridgeRequest(**request("NOPE")))
    assert result.success is False
    assert result.error.code == "UNKNOWN_COMMAND"
    result = dispatcher.dispatch(BridgeRequest(**request("DECOMP", params={})))
    assert result.error.code == "MISSING_PARAMETER"


def test_validation_rejects_extra_fields():
    from reverse_bridge.models.protocol import BridgeRequest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        BridgeRequest(**(request() | {"extra": True}))


@pytest.fixture
def running_server():
    server = BridgeServer(Dispatcher({"mock": MockAdapter()}), ServerConfig(port=0))
    server.start()
    try:
        yield server
    finally:
        server.stop()


def send(server, payload):
    with socket.create_connection(server.address, timeout=2) as client:
        client.sendall(payload)
        stream = client.makefile("rb")
        return json.loads(stream.readline())


def test_server_start_request_and_shutdown(running_server):
    response = send(running_server, json.dumps(request()).encode() + b"\n")
    assert response["id"] == "test-1"
    assert response["success"]
    assert running_server.address is not None
    running_server.stop()
    assert running_server.address is None


def test_server_rejects_invalid_and_unknown_requests(running_server):
    invalid = send(running_server, b"{bad json}\n")
    assert invalid["success"] is False
    assert invalid["error"]["code"] == "INVALID_REQUEST"
    unknown = send(running_server, json.dumps(request("MYSTERY")).encode() + b"\n")
    assert unknown["error"]["code"] == "UNKNOWN_COMMAND"


def test_multiple_requests_on_separate_connections(running_server):
    for n in range(3):
        response = send(running_server, json.dumps(request(request_id=str(n))).encode() + b"\n")
        assert response["id"] == str(n)


def test_server_rejects_oversized_requests():
    server = BridgeServer(Dispatcher({"mock": MockAdapter()}), ServerConfig(port=0, max_request_bytes=128))
    server.start()
    try:
        response = send(server, b"{" + b" " * 140 + b"}\n")
        assert response["success"] is False
        assert response["error"]["code"] == "INVALID_REQUEST"
    finally:
        server.stop()


def test_server_handles_client_timeout():
    server = BridgeServer(Dispatcher({"mock": MockAdapter()}), ServerConfig(port=0, request_timeout=0.15))
    server.start()
    try:
        with socket.create_connection(server.address, timeout=2) as client:
            client.settimeout(2)
            response = json.loads(client.makefile("rb").readline())
        assert response["success"] is False
        assert response["error"]["message"] == "Request timed out"
    finally:
        server.stop()


def test_adapter_failures_do_not_leak_exception_details():
    from reverse_bridge.adapters.base import BaseAdapter
    class BrokenAdapter(BaseAdapter):
        name = "broken"

        def connect(self): pass
        def disconnect(self): pass
        def ping(self): return True
        def execute(self, command, params): raise RuntimeError("private internal detail")

    result = Dispatcher({"broken": BrokenAdapter()}).dispatch(BridgeRequest(**request("INFO", target="broken")))
    assert result.error.code == "ADAPTER_ERROR"
    assert "private" not in result.error.message
