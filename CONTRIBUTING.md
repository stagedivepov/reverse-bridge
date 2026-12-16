# Contributing

Contributions are welcome. For changes that add a real IDA or Ghidra integration, include the exact application versions tested, API limitations, and tests that run without proprietary software where practical.

## Development setup

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

Keep the core independent of vendor APIs, preserve the JSON response envelope, and add only allow-listed read-only commands unless a future design explicitly adds authorization for writes. Do not add arbitrary shell or code execution to the request protocol.

## Pull requests

- Explain the behavior and any protocol changes.
- Add or update tests for changed behavior.
- Update the README for user-visible features and compatibility claims.
- Do not claim an integration works unless it has been exercised against the stated application version.
