"""Server configuration with loopback-safe defaults."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ServerConfig:
    """Transport limits and binding configuration."""

    host: str = "127.0.0.1"
    port: int = 8765
    request_timeout: float = 5.0
    max_request_bytes: int = 64 * 1024
    backlog: int = 16

    def __post_init__(self) -> None:
        if not 0 <= self.port <= 65535:
            raise ValueError("port must be between 0 and 65535")
        if self.request_timeout <= 0 or self.max_request_bytes < 128 or self.backlog < 1:
            raise ValueError("timeouts, request limits, and backlog must be positive")
