"""Command-line entry point."""

import argparse
import logging
import threading

from reverse_bridge.adapters.mock import MockAdapter
from reverse_bridge.core.config import ServerConfig
from reverse_bridge.core.dispatcher import Dispatcher
from reverse_bridge.core.server import BridgeServer


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Reverse Bridge core server")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (default: loopback)")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()
    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO))
    server = BridgeServer(Dispatcher({"mock": MockAdapter()}), ServerConfig(host=args.host, port=args.port))
    try:
        server.start()
        print(f"Reverse Bridge listening on {server.address[0]}:{server.address[1]} (mock adapter)")
        threading.Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        server.stop()


if __name__ == "__main__":
    main()
