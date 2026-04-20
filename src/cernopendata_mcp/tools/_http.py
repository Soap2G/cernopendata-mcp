"""Async HTTP helper for cernopendata-mcp.

Thin wrapper around the shared httpx.AsyncClient that lives in the
lifespan context. Tools that call REST endpoints not covered by
`cernopendata-client` (search, glossary, vocabularies, communities, ...)
go through :func:`get_json`.

The helper stays deliberately small — it does not try to classify
errors. Callers wrap the raised exception with
:func:`cernopendata_mcp.tools._helpers.format_error` so the LLM gets a
Recovery Guide response string.
"""

from __future__ import annotations

from typing import Any

import httpx


async def get_json(
    http: httpx.AsyncClient,
    path: str,
    *,
    params: dict[str, Any] | None = None,
) -> Any:
    """GET a JSON payload from the CERN Open Data REST API.

    Args:
        http: Shared httpx.AsyncClient (base_url already set to
            ``<server>/api`` by the lifespan).
        path: Path relative to the API base. Leading slash is stripped.
            Examples: ``"records"``, ``"/records/_options"``,
            ``f"glossary/{pid}"``.
        params: Query parameters. ``None`` values are dropped. Lists are
            serialised by httpx as repeated keys, which is the shape the
            Invenio REST API expects for multi-valued facets.

    Returns:
        Parsed JSON — typically a dict (with ``hits.hits`` for search
        responses) or a list.

    Raises:
        httpx.HTTPError: on transport errors, timeouts, or non-2xx
            responses. Callers should catch and re-wrap with
            :func:`format_error`.
    """
    cleaned = params
    if params is not None:
        cleaned = {k: v for k, v in params.items() if v is not None}

    response = await http.get(
        path.lstrip("/"),
        params=cleaned,
        headers={"Accept": "application/json"},
    )
    response.raise_for_status()
    return response.json()
