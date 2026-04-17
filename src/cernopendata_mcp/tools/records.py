"""Record retrieval tools: get_record, get_metadata, resolve_record."""

from __future__ import annotations

import json
from typing import Any

from mcp.server.fastmcp import Context, FastMCP  # noqa: TC002

from cernopendata_mcp.tools._helpers import (
    coerce_recid,
    format_error,
    require_one_identifier,
    run_sync,
)

# Fields projected by cod_get_metadata (arcade.dev Response Shaper).
# Chosen to be the most frequently useful subset; full record is one
# abstraction rung up, exposed via cod_get_record.
_COMPACT_FIELDS = (
    "recid",
    "doi",
    "title",
    "type",
    "experiment",
    "collaboration",
    "collections",
    "keywords",
    "categories",
    "abstract",
    "date_created",
    "date_published",
    "run_period",
    "collision_information",
    "accelerator",
    "distribution",
    "license",
)


def register(mcp: FastMCP) -> None:
    """Register record tools."""

    @mcp.tool()
    async def cod_get_record(
        recid: str | int | None = None,
        doi: str | None = None,
        title: str | None = None,
        *,
        ctx: Context[Any, Any],
    ) -> str:
        """Fetch the full JSON record from the CERN Open Data portal.

        Provide exactly one of `recid`, `doi`, or `title`. Returns the
        record as stored in the portal's Invenio database (all fields).
        Responses can be large; prefer `cod_get_metadata` for a compact
        projection of commonly useful fields, or pass a specific `field`
        to `cod_get_metadata` to get a single value.

        Args:
            recid: Numeric record ID (e.g. 1, 12345). Accepts int or str.
            doi: Digital Object Identifier (e.g. "10.7483/OPENDATA.CMS...").
            title: Exact record title (no wildcards).
        """
        guard = require_one_identifier(recid, doi, title)
        if guard is not None:
            return guard

        ctx_data = ctx.request_context.lifespan_context
        searcher = ctx_data["searcher"]
        server = ctx_data["default_server"]
        try:
            recid_int = coerce_recid(recid)
            record = await run_sync(
                searcher.get_record_as_json,
                server=server,
                recid=recid_int,
                doi=doi,
                title=title,
            )
            return json.dumps(record, default=str)
        except Exception as exc:  # noqa: BLE001
            return format_error(exc, recovery=[
                "Verify the recid / doi / title exists on "
                "https://opendata.cern.ch.",
                "Use cod_resolve_record(title=...) to find a recid from "
                "a title.",
                "Read cernopendata://guide for identifier formats.",
            ])

    @mcp.tool()
    async def cod_get_metadata(
        recid: str | int | None = None,
        doi: str | None = None,
        title: str | None = None,
        field: str | None = None,
        *,
        ctx: Context[Any, Any],
    ) -> str:
        """Get a compact metadata projection for a record.

        Returns a curated subset of fields (title, type, experiment,
        collections, keywords, collision info, distribution, license,
        dates, abstract). Pass `field` to return just that one field.
        Provide exactly one of `recid`, `doi`, or `title`.

        For file URIs, use `cod_list_files` / `cod_get_file_urls` instead.
        For the full record JSON, use `cod_get_record`.

        Args:
            recid: Numeric record ID. Accepts int or str.
            doi: Digital Object Identifier.
            title: Exact record title.
            field: Optional single field to return (e.g. "keywords",
                "experiment", "collision_information"). If omitted, the
                compact subset is returned.
        """
        guard = require_one_identifier(recid, doi, title)
        if guard is not None:
            return guard

        ctx_data = ctx.request_context.lifespan_context
        searcher = ctx_data["searcher"]
        server = ctx_data["default_server"]
        try:
            recid_int = coerce_recid(recid)
            record = await run_sync(
                searcher.get_record_as_json,
                server=server,
                recid=recid_int,
                doi=doi,
                title=title,
            )
            # Invenio nests the payload under "metadata"; handle both shapes.
            payload = record.get("metadata", record) if isinstance(record, dict) else record

            if field is not None:
                if not isinstance(payload, dict) or field not in payload:
                    return format_error(
                        KeyError(field),
                        recovery=[
                            "Use cod_get_record to see all available fields.",
                            "Read cernopendata://record-fields for the field "
                            "reference.",
                        ],
                    )
                return json.dumps({field: payload[field]}, default=str)

            if not isinstance(payload, dict):
                return json.dumps(payload, default=str)
            compact = {k: payload[k] for k in _COMPACT_FIELDS if k in payload}
            return json.dumps(compact, default=str)
        except Exception as exc:  # noqa: BLE001
            return format_error(exc, recovery=[
                "Verify the recid / doi / title exists on "
                "https://opendata.cern.ch.",
                "Use cod_resolve_record(title=...) to find a recid from "
                "a title.",
                "Use cod_get_record for the full JSON if a specific field "
                "is missing from the compact projection.",
            ])

    @mcp.tool()
    async def cod_resolve_record(
        doi: str | None = None,
        title: str | None = None,
        *,
        ctx: Context[Any, Any],
    ) -> str:
        """Resolve a DOI or exact title to a numeric record ID.

        Useful when a user pastes a DOI or citation and you need the
        numeric recid to feed into other tools. Provide exactly one of
        `doi` or `title`.

        Args:
            doi: Digital Object Identifier.
            title: Exact record title (no wildcards).
        """
        if bool(doi) == bool(title):
            return format_error(
                ValueError("Provide exactly one of doi or title"),
                recovery=[
                    "Pass either doi or title, not both and not neither.",
                ],
            )

        ctx_data = ctx.request_context.lifespan_context
        searcher = ctx_data["searcher"]
        server = ctx_data["default_server"]
        try:
            recid = await run_sync(
                searcher.get_recid,
                server=server,
                doi=doi,
                title=title,
            )
            return json.dumps({"recid": recid})
        except Exception as exc:  # noqa: BLE001
            return format_error(exc, recovery=[
                "Check spelling of the DOI or title (exact match, no "
                "wildcards).",
                "Browse https://opendata.cern.ch to confirm the record "
                "exists and copy the exact title.",
            ])
