"""Deterministic adapter for local development and tests; no vendor API calls."""

from typing import Any

from reverse_bridge.adapters.base import BaseAdapter


class MockAdapter(BaseAdapter):
    """Simulates an analyzed binary and records no external side effects."""

    def __init__(self, name: str = "mock", *, available: bool = True) -> None:
        self.name = name
        self.version = "mock-1.0"
        self.available = available
        self.connected = False
        self.program = {"name": "sample.bin", "format": "ELF", "architecture": "x86_64", "image_base": "0x400000"}
        self.functions = [
            {"name": "main", "address": "0x401000", "size": 32},
            {"name": "parse_input", "address": "0x401100", "size": 48},
        ]

    def connect(self) -> None:
        if not self.available:
            raise ConnectionError(f"{self.name} adapter is unavailable")
        self.connected = True

    def disconnect(self) -> None:
        self.connected = False

    def ping(self) -> bool:
        return self.available and self.connected

    def execute(self, command: str, params: dict[str, Any]) -> Any:
        if not self.ping():
            raise ConnectionError(f"{self.name} adapter is not connected")
        if command == "INFO":
            return self.program
        if command == "FUNCTIONS":
            return {"items": self.functions, "count": len(self.functions)}
        if command == "FUNCTION_INFO":
            address = params.get("address")
            function = next((f for f in self.functions if f["address"] == address or f["name"] == address), None)
            return function or {"found": False, "query": address}
        if command == "DECOMP":
            return {"address": params.get("address"), "available": False, "reason": "Mock adapter does not decompile."}
        if command == "DISASM":
            return {"address": params.get("address"), "instructions": [], "mock": True}
        if command == "STRINGS":
            return {"items": [], "count": 0}
        if command == "XREF":
            return {"address": params.get("address"), "references": []}
        if command == "SEARCH":
            query = str(params.get("query", "")).casefold()
            found = [f for f in self.functions if query in f["name"].casefold()]
            return {"items": found, "count": len(found), "query": query}
        raise KeyError(command)
