"""Command-line interface for cernopendata-mcp."""

from __future__ import annotations

import argparse

from cernopendata_mcp.server import DEFAULT_SERVER, serve


def main() -> None:
    """Entry point for the cernopendata-mcp command."""
    parser = argparse.ArgumentParser(
        prog="cernopendata-mcp",
        description="MCP Server for the CERN Open Data portal",
    )
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    serve_parser = subparsers.add_parser(
        "serve",
        help="Start the MCP server",
    )
    serve_parser.add_argument(
        "--transport",
        choices=["stdio", "streamable-http"],
        default="stdio",
        help="Transport protocol (default: stdio). Use 'streamable-http' for OpenWebUI / remote clients.",
    )
    serve_parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="Bind address for HTTP transport (default: 0.0.0.0)",
    )
    serve_parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port for HTTP transport (default: 8000)",
    )
    serve_parser.add_argument(
        "--server",
        default=DEFAULT_SERVER,
        help=(
            "CERN Open Data server base URL "
            f"(default: {DEFAULT_SERVER}). Override to point at a mirror "
            "or a local Invenio dev instance."
        ),
    )

    args = parser.parse_args()

    if args.command == "serve":
        serve(
            transport=args.transport,
            host=args.host,
            port=args.port,
            server=args.server,
        )
    else:
        parser.print_help()
