"""Tests for file tools."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from tests.conftest import capture_tools


async def _passthrough(func, *args, **kwargs):
    return func(*args, **kwargs)


@pytest.fixture
def _patch_run_sync():
    with patch("cernopendata_mcp.tools.files.run_sync", side_effect=_passthrough):
        yield


@pytest.mark.usefixtures("_patch_run_sync")
class TestFileTools:
    async def test_list_files_returns_uris_only(self, mock_ctx: MagicMock) -> None:
        from cernopendata_mcp.tools.files import register
        tools = capture_tools(register)

        result = await tools["cod_list_files"](recid=12345, ctx=mock_ctx)
        data = json.loads(result)
        assert data["count"] == 2
        assert data["protocol"] == "http"
        assert data["uris"][0].endswith("file1.root")
        # No size/checksum leaked into token-efficient response.
        assert "size" not in data

    async def test_list_files_xrootd_protocol(self, mock_ctx: MagicMock) -> None:
        from cernopendata_mcp.tools.files import register
        tools = capture_tools(register)

        await tools["cod_list_files"](
            recid=12345, protocol="xrootd", ctx=mock_ctx,
        )
        searcher = mock_ctx.request_context.lifespan_context["searcher"]
        kwargs = searcher.get_files_list.call_args.kwargs
        assert kwargs["protocol"] == "xrootd"
        assert kwargs["verbose"] is False

    async def test_get_file_urls_is_verbose(self, mock_ctx: MagicMock) -> None:
        from cernopendata_mcp.tools.files import register
        tools = capture_tools(register)

        result = await tools["cod_get_file_urls"](recid=12345, ctx=mock_ctx)
        data = json.loads(result)
        assert data["count"] == 2
        assert data["total_size"] == 30_000
        assert data["files"][0]["checksum"] == "adler32:abcd"

    async def test_file_tools_require_identifier(self, mock_ctx: MagicMock) -> None:
        from cernopendata_mcp.tools.files import register
        tools = capture_tools(register)

        none_result = await tools["cod_list_files"](ctx=mock_ctx)
        both_result = await tools["cod_list_files"](
            recid=1, doi="10.1/x", ctx=mock_ctx,
        )
        assert "Recovery steps" in none_result
        assert "Multiple identifiers" in both_result

    async def test_list_files_error_returns_recovery(
        self, mock_ctx: MagicMock,
    ) -> None:
        from cernopendata_mcp.tools.files import register
        tools = capture_tools(register)

        searcher = mock_ctx.request_context.lifespan_context["searcher"]
        searcher.get_files_list.side_effect = RuntimeError("network")

        result = await tools["cod_list_files"](recid=12345, ctx=mock_ctx)
        assert "Error: network" in result
        assert "cod_resolve_record" in result
