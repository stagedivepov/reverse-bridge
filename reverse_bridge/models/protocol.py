"""JSON request and response models for the line-delimited TCP protocol."""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class BridgeRequest(BaseModel):
    """A single command sent by an external client."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: str = Field(min_length=1, max_length=128)
    command: str = Field(min_length=1, max_length=64, pattern=r"^[A-Za-z][A-Za-z0-9_]*$")
    target: str = Field(min_length=1, max_length=32, pattern=r"^[A-Za-z][A-Za-z0-9_-]*$")
    params: dict[str, Any] = Field(default_factory=dict)


class BridgeError(BaseModel):
    """Stable machine-readable error returned by the server."""

    code: str
    message: str


class BridgeResponse(BaseModel):
    """Consistent response envelope preserving the request identifier."""

    id: str | None
    success: bool
    data: Any = None
    error: BridgeError | None = None
