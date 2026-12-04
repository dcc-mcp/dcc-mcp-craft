"""One package entry point for independently owned Craft headless services."""

from __future__ import annotations

import argparse
import json
import signal
import threading
from pathlib import Path

from . import __version__
from .common.host import resolve_cli

PRODUCTS = ("deckcraft", "effectcraft")


def parse_inputs(values):
    inputs = {}
    for value in values:
        name, separator, source = value.partition("=")
        if not separator or not name or not source or name in inputs:
            raise ValueError("each --input must be a unique logical-name=explicit-source-path")
        inputs[name] = source
    return inputs


def main(argv=None):
    parser = argparse.ArgumentParser(description="Core-backed Craft headless adapter candidates")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--product", choices=PRODUCTS)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("info", help="describe this package without starting a host")
    doctor = commands.add_parser("doctor", help="locate a CLI; do not execute or attach")
    doctor.add_argument("--cli")
    serve = commands.add_parser("serve", help="own a new headless native session through Core")
    serve.add_argument("--cli")
    serve.add_argument("--workspace", required=True, type=Path)
    serve.add_argument("--input", action="append", default=[], metavar="NAME=PATH")
    serve.add_argument("--registry-dir")
    args = parser.parse_args(argv)
    if args.command == "info":
        print(
            json.dumps(
                {
                    "package": "dcc-mcp-craft",
                    "version": __version__,
                    "products": list(PRODUCTS),
                    "native_started": False,
                    "gui_supported": False,
                }
            )
        )
        return 0
    if args.product is None:
        parser.error("--product is required for doctor and serve")
    if args.command == "doctor":
        try:
            binary, source = resolve_cli(args.product, args.cli)
        except (OSError, ValueError) as exc:
            print(
                json.dumps(
                    {
                        "product": args.product,
                        "available": False,
                        "configuration_error": str(exc),
                        "native_started": False,
                    }
                )
            )
            return 2
        print(
            json.dumps(
                {
                    "product": args.product,
                    "cli": str(binary) if binary else None,
                    "source": source,
                    "available": binary is not None,
                    "native_started": False,
                    "native_handshake_verified": False,
                    "gui_connected": False,
                }
            )
        )
        return 0 if binary else 1
    try:
        inputs = parse_inputs(args.input)
        if args.product == "deckcraft":
            from .deckcraft.server import DeckCraftMcpServer as Server
        else:
            from .effectcraft.server import EffectCraftMcpServer as Server
        server = Server(cli=args.cli, workspace=args.workspace, input_paths=inputs, registry_dir=args.registry_dir)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.error(str(exc))
    stopped = threading.Event()
    previous_sigterm = signal.getsignal(signal.SIGTERM)
    signal.signal(signal.SIGTERM, lambda *_: stopped.set())
    try:
        handle = server.start(install_atexit_hook=False)
        print(
            json.dumps(
                {
                    "product": args.product,
                    "mcp_url": handle.mcp_url(),
                    "instance_id": server.instance_id,
                    "instance_type": "standalone",
                    "native_handshake_verified": True,
                }
            ),
            flush=True,
        )
        while not stopped.wait(0.5):
            pass
    except KeyboardInterrupt:
        pass
    finally:
        server.stop()
        signal.signal(signal.SIGTERM, previous_sigterm)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
