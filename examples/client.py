"""Minimal example client using the documented newline JSON protocol."""

import json
import socket
import uuid


def call(command: str, params: dict | None = None, *, host="127.0.0.1", port=8765) -> dict:
    request = {"id": str(uuid.uuid4()), "command": command, "target": "mock", "params": params or {}}
    with socket.create_connection((host, port), timeout=5) as connection:
        connection.sendall(json.dumps(request).encode("utf-8") + b"\n")
        return json.loads(connection.makefile("rb").readline())


if __name__ == "__main__":
    print(call("FUNCTIONS"))
