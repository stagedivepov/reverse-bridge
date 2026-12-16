# Reverse Bridge

Reverse Bridge is a Python 3.11+ middleware foundation for querying reverse-engineering tools through a small, validated JSON API. The current release implements **Phase 1**: the TCP server, protocol validation, dispatcher, adapter contract, and a deterministic mock adapter. IDA Pro and Ghidra integrations are scaffolds and are reported as unavailable; they do not yet query real applications.

## Architecture

```mermaid
flowchart LR
  C[Python / automation client] -->|newline-delimited JSON| S[Loopback TCP server]
  S --> V[Pydantic validation]
  V --> D[Command dispatcher]
  D --> A[Adapter interface]
  A --> M[Mock adapter: implemented]
  A -. planned .-> I[IDA adapter]
  A -. planned .-> G[Ghidra adapter]
  C -. planned optional process .-> MCP[MCP adapter]
```

The server and dispatcher depend only on the adapter contract. Tool-specific imports belong inside future adapter implementations. The implementation takes inspiration from the reference project's lightweight TCP boundary and multi-tool architecture while defining a new package structure, request schema, response envelope, and explicit read-only Phase 1 scope.

## Features in this phase

- Loopback TCP server with bounded newline-delimited JSON requests.
- Pydantic request validation; unknown JSON fields are rejected.
- Consistent response envelope and stable error codes.
- Thread-per-connection handling and configurable read timeout.
- Mock adapter supports general status/version and all requested analysis command names.
- Test suite does not require proprietary applications.
- IDA/Ghidra adapter class placeholders fail clearly rather than returning fake analysis.

The mock's empty disassembly, strings, xrefs, and decompilation-unavailable result are simulated data, not analysis results.

## Installation and run

Requires Python 3.11 or newer.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m reverse_bridge --port 8765
```

The process binds to `127.0.0.1` by default. `--host` can change the bind address; exposing it beyond the local machine requires the operator to configure appropriate network controls. Port `0` is supported in the Python API for OS-assigned ephemeral ports.

## Protocol

Each TCP connection carries one UTF-8 JSON request terminated by `\n`; the server returns one JSON response line and closes the connection. The default maximum request is 64 KiB and default socket timeout is five seconds.

Request:

```json
{"id":"request-001","command":"PING","target":"mock","params":{}}
```

Response:

```json
{"id":"request-001","success":true,"data":{"status":"connected"},"error":null}
```

Error response:

```json
{"id":"request-002","success":false,"data":null,"error":{"code":"UNKNOWN_COMMAND","message":"Unsupported command: DOES_NOT_EXIST"}}
```

Request IDs are caller-provided correlation identifiers (1–128 characters); uniqueness across requests is the client's responsibility. The request must include `id`, `command`, `target`, and `params` (an object). Commands and targets are case-insensitive in dispatch. A target must be registered by the server.

## Commands

All commands are read-only. The mock adapter can exercise the protocol for:

| Command | Parameters | Purpose |
| --- | --- | --- |
| `PING` | none | Adapter reachability |
| `INFO` | none | Program metadata |
| `STATUS` | none | Adapter availability |
| `VERSION` | none | Framework and adapter versions |
| `FUNCTIONS` | none | Function listing |
| `FUNCTION_INFO` | `address` | Function metadata |
| `DECOMP` | `address` | Decompiled output when supported by an integration |
| `DISASM` | `address` | Assembly at an address |
| `STRINGS` | optional implementation-specific filters | Binary strings |
| `XREF` | `address` | Cross references |
| `SEARCH` | `query` | Symbol/string search |

Missing required parameters return `MISSING_PARAMETER`. Adapters may expose differing capabilities and metadata; normalization and limitations belong in each adapter's documentation. The Phase 1 mock does not promise real tool results.

## Python client

See [`examples/client.py`](examples/client.py). For example:

```python
from examples.client import call
print(call("FUNCTIONS"))
print(call("FUNCTION_INFO", {"address": "0x401000"}))
```

An example server request can also be sent with any TCP client, as one JSON line. Use the `mock` target while running the included server.

## Integrations and compatibility

### IDA Pro

`IDAAdapter` is an unavailable scaffold. No IDA Pro or IDAPython version is currently supported or claimed. IDAPython APIs cover function enumeration, cross-references, names, and optional Hex-Rays decompilation, but available modules and decompiler capabilities depend on the installed IDA version and license. Before implementation, pin a supported IDA range and validate API behavior inside each supported installation. See the [official IDAPython API reference](https://python.docs.hex-rays.com/index.html).

### Ghidra

`GhidraAdapter` is an unavailable scaffold. No Ghidra version is currently supported or claimed. Ghidra exposes its scripting/API environment through the installed distribution; scripts and API behavior can change between releases. Before implementation, select a version range and validate against its installed API documentation. The [official Ghidra Getting Started documentation](https://github.com/NationalSecurityAgency/ghidra/blob/master/GhidraDocs/GettingStarted.md) describes where the version-specific API Javadocs are distributed.

### MCP

No MCP server or client adapter is implemented in Phase 1. A future optional adapter should use the maintained official [Python MCP SDK](https://github.com/modelcontextprotocol/python-sdk), and be separately installed and launched; this core package does not claim universal AI-agent compatibility.

## Configuration

The Python API accepts `ServerConfig(host, port, request_timeout, max_request_bytes, backlog)`. Defaults are `127.0.0.1`, `8765`, 5 seconds, 64 KiB, and 16 pending connections. Configure logging in the host application using the `reverse_bridge` logger. There are no credentials or arbitrary shell/code execution paths.

## Security

- The default bind is loopback only. Treat any non-loopback bind as a deliberate network exposure.
- Requests are size-limited, time-bounded, schema-validated, and command allow-listed.
- The command surface is read-only. No JSON field is interpreted as code, a shell command, or a filesystem path.
- Adapter exceptions are returned with a generic message to avoid leaking internal details; diagnostic details should be logged privately by a real adapter.
- The current TCP protocol has no authentication or encryption. Keep it on loopback or place it behind an explicitly secured transport before remote use.

## Development and tests

```bash
python -m pip install -e ".[dev]"
pytest
```

Tests use only the mock adapter and local sockets. They cover validation, dispatch, invalid/unknown requests, missing parameters, adapter failures, multiple connections, and server lifecycle.

## Troubleshooting

- **Connection refused:** start the server and confirm host/port match the client.
- **Invalid request:** send a single UTF-8 JSON object terminated by a newline and include all required fields.
- **Adapter unavailable:** the requested adapter is not connected or is an unimplemented scaffold. The default CLI only registers `mock`.
- **Port in use:** choose a different `--port` value.

## Roadmap

1. Phase 1 (current): protocol, server, dispatcher, mock adapter.
2. Phase 2: reusable Python client and expanded integration/timeout tests.
3. Phase 3: versioned Ghidra script/IPC adapter and compatibility matrix.
4. Phase 4: versioned IDAPython adapter and optional Hex-Rays capability detection.
5. Phase 5: optional MCP server backed by the Python client/core.
6. Phase 6: packaging hardening, operational docs, and release readiness.

## Reference

The architecture was informed by [IDA-Ghidra-bridge](https://github.com/oscarsantanaarias/IDA-Ghidra-bridge), whose README describes a TCP bridge between reverse-engineering applications and external clients. Reverse Bridge is an independent implementation and does not copy that repository's code.
