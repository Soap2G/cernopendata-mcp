"""Tests for the optional XRootD directory tool."""

from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from tests.conftest import capture_tools


async def _passthrough(func, *args, **kwargs):
    return func(*args, **kwargs)


@pytest.fixture
def _patch_run_sync():
    with patch("cernopendata_mcp.tools.directory.run_sync", side_effect=_passthrough):
        yield


@pytest.mark.usefixtures("_patch_run_sync")
class TestDirectoryTool:
    async def test_list_directory_happy_path(self, mock_ctx: MagicMock) -> None:
        from cernopendata_mcp.tools.directory import register
        tools = capture_tools(register)

        result = await tools["cod_list_directory"](
            path="/eos/opendata/cms/Run2011A/Jet",
            ctx=mock_ctx,
        )
        data = json.loads(result)
        assert data["count"] == 2
        assert data["path"].endswith("/Jet")

    async def test_xrootd_missing_returns_recovery(
        self, mock_ctx_no_xrootd: MagicMock,
    ) -> None:
        from cernopendata_mcp.tools.directory import register
        tools = capture_tools(register)

        result = await tools["cod_list_directory"](
            path="/eos/opendata/cms",
            ctx=mock_ctx_no_xrootd,
        )
        assert "XRootD Python bindings not available" in result
        assert "cernopendata-mcp[xrootd]" in result

    async def test_walker_error_returns_recovery(self, mock_ctx: MagicMock) -> None:
        from cernopendata_mcp.tools.directory import register
        tools = capture_tools(register)

        walker = mock_ctx.request_context.lifespan_context["walker"]
        walker.get_list_directory.side_effect = RuntimeError("timeout")

        result = await tools["cod_list_directory"](
            path="/eos/opendata/cms",
            ctx=mock_ctx,
        )
        assert "Error: timeout" in result
        assert "recursive=False" in result
