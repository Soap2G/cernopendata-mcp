"""FastMCP server setup for cernopendata-mcp."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

from mcp.server.fastmcp import FastMCP

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator

from cernopendata_mcp.nomenclature import CERN_OPEN_DATA_GUIDE
from cernopendata_mcp.resources import register as register_resources
from cernopendata_mcp.tools import directory, files, glossary, records, search

DEFAULT_SERVER = "https://opendata.cern.ch"

_INSTRUCTIONS = (
    "MCP server for the CERN Open Data portal (https://opendata.cern.ch). "
    "Provides tools to resolve and retrieve records from the portal's Invenio "
    "API, list the data files attached to a record, and (optionally) browse "
    "the underlying EOSPUBLIC directory tree via XRootD. Records are "
    "identified by `recid` (numeric), `doi`, or exact `title`. No "
    "authentication is required — all published data is public.\n\n"
    + CERN_OPEN_DATA_GUIDE
)


def _make_mcp(
    host: str = "127.0.0.1",
    port: int = 8000,
    server: str = DEFAULT_SERVER,
) -> FastMCP:
    """Build and return a configured FastMCP instance.

    Args:
        host: Bind address (passed to FastMCP for HTTP transport).
        port: Port (passed to FastMCP for HTTP transport).
        server: CERN Open Data base URL forwarded to cernopendata_client
            calls via the lifespan context.
    """

    @asynccontextmanager
    async def _lifespan(_server: FastMCP) -> AsyncGenerator[dict[str, Any], None]:
        """Initialise cernopendata-client + shared httpx client.

        - Imports `searcher` unconditionally (required for record + file tools).
        - Attempts to import `walker` (XRootD); keeps it ``None`` on failure
          so cod_list_directory can report a clear "not available" message
          without aborting server startup.
        - Opens a single ``httpx.AsyncClient`` bound to ``<server>/api`` for
          tools that call the Invenio REST API directly (search, glossary,
          etc.). The client is closed when the lifespan exits.
        """
        import cernopendata_client.searcher as searcher  # noqa: PLC0415

        try:
            import cernopendata_client.walker as walker  # noqa: PLC0415
        except Exception:  # noqa: BLE001
            walker = None  # XRootD bindings missing

        import httpx  # noqa: PLC0415

        api_base = f"{server.rstrip('/')}/api"
        async with httpx.AsyncClient(base_url=api_base, timeout=30.0) as http:
            yield {
                "searcher": searcher,
                "walker": walker,
                "default_server": server,
                "api_base": api_base,
                "http": http,
            }

    mcp = FastMCP(
        "cernopendata-mcp",
        lifespan=_lifespan,
        instructions=_INSTRUCTIONS,
        host=host,
        port=port,
    )

    for _module in [records, files, directory, search, glossary]:
        _module.register(mcp)

    register_resources(mcp)

    return mcp


def serve(
    transport: str = "stdio",
    host: str = "0.0.0.0",
    port: int = 8000,
    server: str = DEFAULT_SERVER,
) -> None:
    """Start the MCP server.

    Args:
        transport: Transport protocol — "stdio" for CLI usage,
            "streamable-http" for HTTP (OpenWebUI, remote clients).
        host: Bind address for HTTP transport (default "0.0.0.0").
        port: Port for HTTP transport (default 8000).
        server: CERN Open Data base URL (default: the public portal).
    """
    mcp = _make_mcp(host=host, port=port, server=server)
    mcp.run(transport=transport)
