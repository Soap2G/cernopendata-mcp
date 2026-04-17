"""Tests for record tools."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from tests.conftest import capture_tools


async def _passthrough(func, *args, **kwargs):
    return func(*args, **kwargs)


@pytest.fixture
def _patch_run_sync():
    with patch("cernopendata_mcp.tools.records.run_sync", side_effect=_passthrough):
        yield


@pytest.mark.usefixtures("_patch_run_sync")
class TestRecordTools:
    async def test_get_record_by_recid(self, mock_ctx: MagicMock) -> None:
        from cernopendata_mcp.tools.records import register
        tools = capture_tools(register)

        result = await tools["cod_get_record"](recid=12345, ctx=mock_ctx)
        data = json.loads(result)
        assert data["metadata"]["recid"] == 12345
        assert data["metadata"]["experiment"] == "CMS"

    async def test_get_record_recid_as_string_is_coerced(
        self, mock_ctx: MagicMock,
    ) -> None:
        from cernopendata_mcp.tools.records import register
        tools = capture_tools(register)

        await tools["cod_get_record"](recid="12345", ctx=mock_ctx)
        searcher = mock_ctx.request_context.lifespan_context["searcher"]
        # Verify the recid was passed through as an int, not a str.
        kwargs = searcher.get_record_as_json.call_args.kwargs
        assert kwargs["recid"] == 12345

    async def test_get_record_requires_one_identifier(
        self, mock_ctx: MagicMock,
    ) -> None:
        from cernopendata_mcp.tools.records import register
        tools = capture_tools(register)

        result = await tools["cod_get_record"](ctx=mock_ctx)
        assert "No identifier provided" in result
        assert "Recovery steps" in result

    async def test_get_record_rejects_multiple_identifiers(
        self, mock_ctx: MagicMock,
    ) -> None:
        from cernopendata_mcp.tools.records import register
        tools = capture_tools(register)

        result = await tools["cod_get_record"](
            recid=1, doi="10.1234/abc", ctx=mock_ctx,
        )
        assert "Multiple identifiers provided" in result

    async def test_get_metadata_compact_projection(self, mock_ctx: MagicMock) -> None:
        from cernopendata_mcp.tools.records import register
        tools = capture_tools(register)

        result = await tools["cod_get_metadata"](recid=12345, ctx=mock_ctx)
        data = json.loads(result)
        assert data["recid"] == 12345
        assert data["title"] == "Example CMS primary dataset"
        assert "keywords" in data
        # Verify that Invenio's "metadata" wrapper was unwrapped.
        assert "metadata" not in data

    async def test_get_metadata_single_field(self, mock_ctx: MagicMock) -> None:
        from cernopendata_mcp.tools.records import register
        tools = capture_tools(register)

        result = await tools["cod_get_metadata"](
            recid=12345, field="keywords", ctx=mock_ctx,
        )
        data = json.loads(result)
        assert data == {"keywords": ["electron", "jet"]}

    async def test_get_metadata_missing_field_returns_recovery(
        self, mock_ctx: MagicMock,
    ) -> None:
        from cernopendata_mcp.tools.records import register
        tools = capture_tools(register)

        result = await tools["cod_get_metadata"](
            recid=12345, field="does_not_exist", ctx=mock_ctx,
        )
        assert "Error:" in result
        assert "cod_get_record" in result  # recovery mentions fallback tool

    async def test_resolve_record_by_title(self, mock_ctx: MagicMock) -> None:
        from cernopendata_mcp.tools.records import register
        tools = capture_tools(register)

        result = await tools["cod_resolve_record"](
            title="Example CMS primary dataset", ctx=mock_ctx,
        )
        data = json.loads(result)
        assert data["recid"] == 12345

    async def test_resolve_record_requires_exactly_one(
        self, mock_ctx: MagicMock,
    ) -> None:
        from cernopendata_mcp.tools.records import register
        tools = capture_tools(register)

        neither = await tools["cod_resolve_record"](ctx=mock_ctx)
        both = await tools["cod_resolve_record"](
            doi="10.1/x", title="y", ctx=mock_ctx,
        )
        assert "Error" in neither and "Error" in both

    async def test_get_record_error_returns_recovery_guide(
        self, mock_ctx: MagicMock,
    ) -> None:
        from cernopendata_mcp.tools.records import register
        tools = capture_tools(register)

        searcher = mock_ctx.request_context.lifespan_context["searcher"]
        searcher.get_record_as_json.side_effect = RuntimeError("boom")

        result = await tools["cod_get_record"](recid=12345, ctx=mock_ctx)
        assert "Error: boom" in result
        assert "Recovery steps" in result
        assert "cod_resolve_record" in result
