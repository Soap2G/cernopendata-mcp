"""Glossary lookup tools.

Wraps the Invenio REST endpoints:
- ``GET /api/glossary``            → browse/search terms
- ``GET /api/glossary/<pid_value>`` → full entry for a single term

Glossary entries define HEP and portal-specific terminology (AOD,
MiniAOD, DAS path, GenSim, FastSim, …). They are invaluable for an LLM
agent that needs to resolve jargon on demand.
"""

from __future__ import annotations

import json
from typing import Any

from mcp.server.fastmcp import Context, FastMCP  # noqa: TC002

from cernopendata_mcp.tools._helpers import format_error
from cernopendata_mcp.tools._http import get_json

_MAX_GLOSSARY_PAGE_SIZE = 200


def _summarise_entry(entry: Any) -> dict[str, Any]:
    """Reduce a glossary hit to (id, term, short_definition)."""
    if not isinstance(entry, dict):
        return {"value": entry}
    meta = entry.get("metadata") if isinstance(entry.get("metadata"), dict) else entry
    return {
        "id": entry.get("id"),
        "term": meta.get("term") or meta.get("anchor") or meta.get("title"),
        "short_definition": meta.get("short_definition")
            or meta.get("definition")
            or meta.get("description"),
    }


def _extract_total(payload: Any) -> int | None:
    if not isinstance(payload, dict):
        return None
    hits = payload.get("hits")
    if not isinstance(hits, dict):
        return None
    total = hits.get("total")
    if isinstance(total, dict):
        return total.get("value")
    if isinstance(total, int):
        return total
    return None


def register(mcp: FastMCP) -> None:
    """Register glossary tools."""

    @mcp.tool()
    async def cod_list_glossary(
        q: str | None = None,
        page: int = 1,
        size: int = 50,
        *,
        ctx: Context[Any, Any],
    ) -> str:
        """List or search CERN Open Data glossary entries.

        Returns compact ``{id, term, short_definition}`` entries. Use
        ``cod_get_glossary_term(term_id)`` to fetch the full entry (long
        definition, related terms, references) for a hit.

        Args:
            q: Free-text filter applied across term and definition
                fields. Omit to browse everything (paginated).
            page: Page number, 1-indexed.
            size: Entries per page (1-200, default 50).
        """
        size = max(1, min(size, _MAX_GLOSSARY_PAGE_SIZE))
        page = max(1, page)

        params: dict[str, Any] = {"q": q, "page": page, "size": size}
        http = ctx.request_context.lifespan_context["http"]
        try:
            payload = await get_json(http, "/glossary", params=params)
        except Exception as exc:  # noqa: BLE001
            return format_error(exc, recovery=[
                "Try a looser q= filter, or omit it to browse all terms.",
                "If you already know the term id, use "
                "cod_get_glossary_term(term_id).",
            ])

        hits_block = payload.get("hits") if isinstance(payload, dict) else None
        raw_hits = hits_block.get("hits", []) if isinstance(hits_block, dict) else []
        entries = [_summarise_entry(h) for h in raw_hits]

        return json.dumps({
            "total": _extract_total(payload),
            "page": page,
            "size": size,
            "returned": len(entries),
            "entries": entries,
        }, default=str)

    @mcp.tool()
    async def cod_get_glossary_term(
        term_id: str,
        *,
        ctx: Context[Any, Any],
    ) -> str:
        """Fetch a full glossary entry by id.

        Returns the complete Invenio record for a glossary term
        (definition, related terms, references, external links).

        Args:
            term_id: The glossary entry's ``pid_value`` / ``id`` as
                returned by ``cod_list_glossary``. Typically a short
                slug like ``"aod"`` or ``"das-path"``.
        """
        http = ctx.request_context.lifespan_context["http"]
        try:
            payload = await get_json(http, f"/glossary/{term_id}")
        except Exception as exc:  # noqa: BLE001
            return format_error(exc, recovery=[
                "Use cod_list_glossary(q='...') to find the correct "
                "term id (ids are slugs, not free-text terms).",
            ])
        return json.dumps(payload, default=str)
