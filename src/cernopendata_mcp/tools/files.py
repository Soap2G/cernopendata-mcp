"""File URI tools for CERN Open Data records."""

from __future__ import annotations

import json
from typing import Any, Literal

from mcp.server.fastmcp import Context, FastMCP  # noqa: TC002

from cernopendata_mcp.tools._helpers import (
    coerce_recid,
    format_error,
    require_one_identifier,
    run_sync,
)


async def _fetch_files(
    ctx_data: dict[str, Any],
    recid: str | int | None,
    doi: str | None,
    title: str | None,
    protocol: str,
    expand: bool,
    verbose: bool,
) -> list[tuple[str, int, str]] | list[str]:
    """Shared fetch helper.

    Resolves the record then calls searcher.get_files_list. When
    verbose=True the underlying call returns (uri, size, checksum)
    tuples; otherwise it returns bare URIs.
    """
    searcher = ctx_data["searcher"]
    server = ctx_data["default_server"]
    recid_int = coerce_recid(recid)
    record = await run_sync(
        searcher.get_record_as_json,
        server=server,
        recid=recid_int,
        doi=doi,
        title=title,
    )
    return await run_sync(
        searcher.get_files_list,
        server=server,
        record_json=record,
        protocol=protocol,
        expand=expand,
        verbose=verbose,
    )


def register(mcp: FastMCP) -> None:
    """Register file tools."""

    @mcp.tool()
    async def cod_list_files(
        recid: str | int | None = None,
        doi: str | None = None,
        title: str | None = None,
        protocol: Literal["http", "xrootd"] = "http",
        expand: bool = True,
        *,
        ctx: Context[Any, Any],
    ) -> str:
        """List data file URIs attached to a record.

        Token-efficient variant: returns just the URIs (no size or
        checksum). Use `cod_get_file_urls` when you need sizes and
        checksums (e.g. for integrity checks or transfer planning).

        Provide exactly one of `recid`, `doi`, or `title`. Records often
        reference **file indexes** — text files listing the real data
        files. By default `expand=True` dereferences them so you get the
        actual data URIs.

        Args:
            recid: Numeric record ID.
            doi: Digital Object Identifier.
            title: Exact record title.
            protocol: "http" (default, HTTPS download URL) or "xrootd"
                (root:// streaming URL for ROOT / uproot / coffea).
            expand: If True (default), file indexes are dereferenced to
                their underlying file URIs. Set False for the raw list
                exactly as the record stores it.
        """
        guard = require_one_identifier(recid, doi, title)
        if guard is not None:
            return guard

        try:
            files = await _fetch_files(
                ctx.request_context.lifespan_context,
                recid, doi, title, protocol, expand, verbose=False,
            )
        except Exception as exc:  # noqa: BLE001
            return format_error(exc, recovery=[
                "Verify the record exists with cod_resolve_record.",
                "Try protocol='xrootd' if 'http' fails, or vice versa.",
                "Set expand=False to see the raw (possibly file-index) "
                "entries.",
            ])

        uris = [f if isinstance(f, str) else f[0] for f in files]
        return json.dumps({"count": len(uris), "protocol": protocol, "uris": uris})

    @mcp.tool()
    async def cod_get_file_urls(
        recid: str | int | None = None,
        doi: str | None = None,
        title: str | None = None,
        protocol: Literal["http", "xrootd"] = "http",
        expand: bool = True,
        *,
        ctx: Context[Any, Any],
    ) -> str:
        """Get file URIs with size and checksum for a record.

        Verbose variant that returns URI + size (bytes) + checksum per
        file. Use this for transfer planning or integrity verification.
        For just the URIs, prefer `cod_list_files` — the response is
        smaller.

        Provide exactly one of `recid`, `doi`, or `title`.

        Args:
            recid: Numeric record ID.
            doi: Digital Object Identifier.
            title: Exact record title.
            protocol: "http" (default) or "xrootd".
            expand: Dereference file indexes (default True).
        """
        guard = require_one_identifier(recid, doi, title)
        if guard is not None:
            return guard

        try:
            files = await _fetch_files(
                ctx.request_context.lifespan_context,
                recid, doi, title, protocol, expand, verbose=True,
            )
        except Exception as exc:  # noqa: BLE001
            return format_error(exc, recovery=[
                "Verify the record exists with cod_resolve_record.",
                "Try protocol='xrootd' if 'http' fails, or vice versa.",
            ])

        entries: list[dict[str, Any]] = []
        total_size = 0
        for f in files:
            # Accept tuple (uri, size, checksum) or dict-like shapes.
            if isinstance(f, tuple) and len(f) >= 3:
                uri, size, checksum = f[0], f[1], f[2]
            elif isinstance(f, dict):
                uri = f.get("uri") or f.get("url") or f.get("filename")
                size = f.get("size", 0)
                checksum = f.get("checksum", "")
            else:
                uri, size, checksum = str(f), 0, ""
            try:
                total_size += int(size)
            except (TypeError, ValueError):
                pass
            entries.append({"uri": uri, "size": size, "checksum": checksum})

        return json.dumps({
            "count": len(entries),
            "total_size": total_size,
            "protocol": protocol,
            "files": entries,
        }, default=str)
