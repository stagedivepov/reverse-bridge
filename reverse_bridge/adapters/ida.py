"""IDA adapter placeholder.

IDA integration must run inside a compatible IDA/IDAPython environment. It is
intentionally not represented as working until a versioned implementation is
provided and validated against the target IDA installation.
"""

from typing import Any

from reverse_bridge.adapters.base import BaseAdapter


class IDAAdapter(BaseAdapter):
    """Explicitly unavailable scaffold for future IDAPython integration."""

    name = "ida"

    def connect(self) -> None:
        raise RuntimeError("IDA integration is planned; no IDAPython adapter is implemented yet")

    def disconnect(self) -> None:
        return None

    def ping(self) -> bool:
        return False

    def execute(self, command: str, params: dict[str, Any]) -> Any:
        raise RuntimeError("IDA integration is not implemented")
