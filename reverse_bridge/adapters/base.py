"""Adapter contract shared by every reverse-engineering backend."""

from abc import ABC, abstractmethod
from typing import Any


class BaseAdapter(ABC):
    """Application boundary; core code never imports vendor APIs."""

    name: str
    version: str | None = None

    @abstractmethod
    def connect(self) -> None:
        """Prepare the application integration, raising on failure."""

    @abstractmethod
    def disconnect(self) -> None:
        """Release integration resources."""

    @abstractmethod
    def ping(self) -> bool:
        """Return whether the target application is reachable."""

    @abstractmethod
    def execute(self, command: str, params: dict[str, Any]) -> Any:
        """Execute one allow-listed, read-only command."""
