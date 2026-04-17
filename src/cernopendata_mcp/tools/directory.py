"""Optional XRootD directory-listing tool.

Registers `cod_list_directory`. If the XRootD Python bindings are not
installed, the tool still registers but returns a helpful recovery
message so the LLM knows how to proceed (or which extra to install).
"""

from __future__ import annotations

import json
from typing import Any

from mcp.server.fastmcp import Context, FastMCP  # noqa: TC002

from cernopendata_mcp.tools._helpers import format_error, run_sync

_XROOTD_MISSING_MESSAGE = format_error(
    RuntimeError("XRootD Python bindings not available"),
    recovery=[
        "Install the optional XRootD extra: "
        "pip install 'cernopendata-mcp[xrootd]'",
        "Or use cod_list_files to get file URIs directly from a record.",
    ],
)


def register(mcp: FastMCP) -> None:
    """Register the directory tool (always — missing XRootD is reported at call time)."""

    @mcp.tool()
    async def cod_list_directory(
        path: str,
        recursive: bool = False,
        timeout: int = 60,
        *,
        ctx: Context[Any, Any],
    ) -> str:
        """List files in an EOSPUBLIC CERN Open Data directory (XRootD).

        Useful when you need to browse the underlying storage tree, e.g.
        for campaign-level nanoAOD directories whose records point to
        file-indexes rather than explicit file lists. Requires the
        optional `xrootd` extra — install with
        `pip install 'cernopendata-mcp[xrootd]'`.

        Args:
            path: Directory path under root://eospublic.cern.ch/, e.g.
                "/eos/opendata/cms/Run2011A/Jet/AOD/12Oct2013-v1/20000".
            recursive: If True, walk subdirectories (slower; use with
                care — campaign directories can contain >10k files).
            timeout: Per-call timeout in seconds (default 60).
        """
        walker = ctx.request_context.lifespan_context.get("walker")
        if walker is None:
            return _XROOTD_MISSING_MESSAGE

        try:
            entries = await run_sync(
                walker.get_list_directory,
                path,
                recursive,
                timeout,
            )
        except Exception as exc:  # noqa: BLE001
            return format_error(exc, recovery=[
                "Verify the path is correct and points under /eos/opendata.",
                "Try recursive=False for a shallow listing.",
                "Increase timeout for very large directories.",
            ])

        return json.dumps({
            "path": path,
            "recursive": recursive,
            "count": len(entries),
            "entries": list(entries),
        }, default=str)
