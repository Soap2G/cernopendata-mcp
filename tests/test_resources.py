"""Tests for MCP resources."""

from __future__ import annotations

from unittest.mock import MagicMock

from cernopendata_mcp.resources import register


def test_resources_registered() -> None:
    """Verify all resources are registered with the MCP server."""
    mcp = MagicMock()
    registered: list[str] = []

    def capture_resource(uri, **kwargs):
        def decorator(func):
            registered.append(uri)
            return func
        return decorator

    mcp.resource = capture_resource
    register(mcp)

    assert "cernopendata://guide" in registered
    assert "cernopendata://record-fields" in registered


def test_resource_content() -> None:
    """Verify nomenclature strings are non-empty and on-topic."""
    from cernopendata_mcp.nomenclature import (
        CERN_OPEN_DATA_GUIDE,
        RECORD_FIELDS_REFERENCE,
    )

    assert len(CERN_OPEN_DATA_GUIDE) > 100
    assert len(RECORD_FIELDS_REFERENCE) > 100
    assert "recid" in CERN_OPEN_DATA_GUIDE
    assert "experiment" in CERN_OPEN_DATA_GUIDE.lower()
    assert "doi" in RECORD_FIELDS_REFERENCE.lower()
