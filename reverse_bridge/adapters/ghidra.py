"""Ghidra adapter placeholder; no Ghidra API is imported by the core."""

from typing import Any

from reverse_bridge.adapters.base import BaseAdapter


class GhidraAdapter(BaseAdapter):
    """Explicitly unavailable scaffold for a future Ghidra script/IPC bridge."""

    name = "ghidra"

    def connect(self) -> None:
        raise RuntimeError("Ghidra integration is planned; no Ghidra adapter is implemented yet")

    def disconnect(self) -> None:
        return None

    def ping(self) -> bool:
        return False

    def execute(self, command: str, params: dict[str, Any]) -> Any:
        raise RuntimeError("Ghidra integration is not implemented")
