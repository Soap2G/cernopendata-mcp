"""Shared helpers for cernopendata-mcp tool implementations."""

from __future__ import annotations

import asyncio
from typing import Any


async def run_sync(func: Any, *args: Any, **kwargs: Any) -> Any:
    """Run a synchronous cernopendata-client call in a thread.

    cernopendata-client uses blocking HTTP (requests) and, when XRootD is
    available, blocking C++ calls. This wrapper offloads them to asyncio's
    thread pool so the MCP event loop stays responsive.

    Args:
        func: A callable (e.g. searcher.get_record_as_json).
        *args: Positional arguments forwarded to func.
        **kwargs: Keyword arguments forwarded to func.

    Returns:
        Whatever func returns.
    """
    return await asyncio.to_thread(func, *args, **kwargs)


def format_error(exc: Exception, *, recovery: list[str] | None = None) -> str:
    """Format an error with recovery guidance for the LLM.

    Follows the arcade.dev Recovery Guide pattern: errors should teach,
    not just fail. Each message includes what went wrong plus concrete,
    actionable steps the agent can take to recover.

    Args:
        exc: The caught exception.
        recovery: Suggested next actions the agent can take.

    Returns:
        A structured error string with actionable guidance.
    """
    parts = [f"Error: {exc}"]
    if recovery:
        parts.append("Recovery steps:")
        parts.extend(f"- {step}" for step in recovery)
    return "\n".join(parts)


def require_one_identifier(
    recid: str | int | None,
    doi: str | None,
    title: str | None,
) -> str | None:
    """Validate that exactly one of recid / doi / title is provided.

    Returns None on success, or a formatted error string on failure
    (either "none provided" or "multiple provided"). The caller can
    return the string directly to the LLM — it already contains a
    Recovery Guide.
    """
    provided = [
        name for name, val in
        (("recid", recid), ("doi", doi), ("title", title)) if val
    ]
    if not provided:
        return format_error(
            ValueError("No identifier provided"),
            recovery=[
                "Pass exactly one of recid (numeric), doi, or title.",
                "Read cernopendata://guide for how records are identified.",
            ],
        )
    if len(provided) > 1:
        return format_error(
            ValueError(
                f"Multiple identifiers provided ({', '.join(provided)})"
            ),
            recovery=[
                "Pass only one of recid, doi, or title — they must be "
                "mutually exclusive.",
            ],
        )
    return None


def coerce_recid(recid: str | int | None) -> int | None:
    """Coerce a recid parameter to int.

    Tools accept `recid` as either str or int (arcade.dev Parameter
    Coercion pattern). Returns None if the input is None.

    Raises:
        ValueError: if the input cannot be parsed as an integer.
    """
    if recid is None:
        return None
    if isinstance(recid, int):
        return recid
    try:
        return int(str(recid).strip())
    except ValueError as exc:
        msg = f"recid must be an integer, got {recid!r}"
        raise ValueError(msg) from exc
