"""Record search + search-options tools.

Wraps the Invenio REST endpoints:
- ``GET /api/records/``         → free-text + faceted search
- ``GET /api/records/_options`` → live facet / sort / filter surface

Both calls go through :func:`cernopendata_mcp.tools._http.get_json`.

Search hits are reshaped into a token-efficient summary
(arcade.dev Response Shaper). Use ``cod_get_metadata`` /
``cod_get_record`` to drill into a specific hit.
"""

from __future__ import annotations

import json
from typing import Any

from mcp.server.fastmcp import Context, FastMCP  # noqa: TC002

from cernopendata_mcp.tools._helpers import format_error
from cernopendata_mcp.tools._http import get_json

_MAX_PAGE_SIZE = 50


def _summarise_hit(hit: Any) -> dict[str, Any]:
    """Project a raw search hit into a small, agent-friendly dict.

    Invenio wraps record metadata under a ``metadata`` key and keeps the
    identifier at the top level (``id``). We fall back to top-level keys
    so this also works when the endpoint returns a flat document.
    """
    if not isinstance(hit, dict):
        return {"value": hit}
    meta = hit.get("metadata") if isinstance(hit.get("metadata"), dict) else hit
    return {
        "recid": hit.get("id") or meta.get("recid"),
        "title": meta.get("title"),
        "experiment": meta.get("experiment"),
        "type": meta.get("type"),
        "doi": meta.get("doi"),
        "collections": meta.get("collections"),
        "date_created": meta.get("date_created"),
    }


def _extract_total(payload: Any) -> int | None:
    """Pull the ``hits.total`` value out of an Invenio search response.

    ElasticSearch 7+ returns ``{"value": N, "relation": "eq"|"gte"}``.
    Older responses returned a bare int. Handle both.
    """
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
    """Register search tools."""

    @mcp.tool()
    async def cod_search_records(  # noqa: PLR0913
        q: str | None = None,
        experiment: str | None = None,
        record_type: str | None = None,
        collection: str | None = None,
        keywords: str | None = None,
        year: str | None = None,
        sort: str = "mostrecent",
        page: int = 1,
        size: int = 10,
        *,
        ctx: Context[Any, Any],
    ) -> str:
        """Search CERN Open Data records with free-text + faceted filters.

        Returns a compact per-hit summary (recid, title, experiment, type,
        doi, collections, date_created). Use ``cod_get_metadata`` or
        ``cod_get_record`` to drill into a specific hit. This is the
        primary discovery tool — call it before exact-match lookup when
        the user has not supplied a recid / DOI / exact title.

        Args:
            q: Free-text query. ElasticSearch syntax is supported, e.g.
                ``"higgs"``, ``"title:higgs"``,
                ``"keywords:electron AND experiment:CMS"``.
            experiment: Facet filter on experiment — one of CMS, ATLAS,
                LHCb, ALICE, OPERA.
            record_type: Facet filter on record type, e.g. ``"Dataset"``,
                ``"Software"``, ``"Documentation"``, ``"Environment"``,
                ``"Tool"``, ``"Supplementaries"``. Maps to the portal's
                ``type`` facet.
            collection: Filter by collection name, e.g.
                ``"CMS-Primary-Datasets-2011"``.
            keywords: Comma-separated keyword list; all must match (AND).
                Use ``cod_search_options`` to see live valid values.
            year: Filter by creation year (string, e.g. ``"2014"``).
            sort: Portal sort key (``"mostrecent"``, ``"bestmatch"``, ...).
                Call ``cod_search_options`` to see supported values.
            page: Page number, 1-indexed.
            size: Hits per page (1-50). Keep small for token efficiency.
        """
        size = max(1, min(size, _MAX_PAGE_SIZE))
        page = max(1, page)

        params: dict[str, Any] = {
            "q": q,
            "experiment": experiment,
            "type": record_type,
            "collections": collection,
            "year": year,
            "sort": sort,
            "page": page,
            "size": size,
        }
        if keywords:
            params["keywords"] = [
                k.strip() for k in keywords.split(",") if k.strip()
            ]

        http = ctx.request_context.lifespan_context["http"]
        try:
            payload = await get_json(http, "/records", params=params)
        except Exception as exc:  # noqa: BLE001
            return format_error(exc, recovery=[
                "Use cod_search_options to list valid facet names and "
                "sort keys.",
                "Try dropping a filter (e.g. keywords= or experiment=) or "
                "the q= query and retry.",
                "Read cernopendata://guide for how records are organised.",
            ])

        hits_block = payload.get("hits") if isinstance(payload, dict) else None
        raw_hits = hits_block.get("hits", []) if isinstance(hits_block, dict) else []
        summaries = [_summarise_hit(h) for h in raw_hits]

        return json.dumps({
            "total": _extract_total(payload),
            "page": page,
            "size": size,
            "returned": len(summaries),
            "sort": sort,
            "hits": summaries,
        }, default=str)

    @mcp.tool()
    async def cod_search_options(
        *,
        ctx: Context[Any, Any],
    ) -> str:
        """Return the live search surface for ``/records``.

        Wraps ``GET /records/_options``. Response lists the current facets,
        sort keys, and filters the portal accepts — call this when a
        search returns nothing and you suspect a wrong facet name, or
        when advertising the searchable fields to a user.
        """
        http = ctx.request_context.lifespan_context["http"]
        try:
            payload = await get_json(http, "/records/_options")
        except Exception as exc:  # noqa: BLE001
            return format_error(exc, recovery=[
                "The portal may be temporarily unreachable — try again, "
                "then check https://opendata.cern.ch/ping manually.",
            ])
        return json.dumps(payload, default=str)
