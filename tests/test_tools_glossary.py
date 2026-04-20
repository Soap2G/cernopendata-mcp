"""Tests for the glossary tools."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tests.conftest import capture_tools

_SAMPLE_LIST_RESPONSE = {
    "hits": {
        "total": {"value": 3, "relation": "eq"},
        "hits": [
            {
                "id": "aod",
                "metadata": {
                    "term": "AOD",
                    "short_definition": "Analysis Object Data format.",
                    "definition": "Long definition omitted in listing.",
                },
            },
            {
                "id": "das-path",
                "metadata": {
                    "term": "DAS path",
                    "short_definition": "CMS Data Aggregation System path.",
                },
            },
            {
                "id": "gensim",
                "metadata": {
                    "anchor": "GenSim",
                    "description": "Generator + Simulation step.",
                },
            },
        ],
    },
}

_SAMPLE_TERM_RESPONSE = {
    "id": "aod",
    "metadata": {
        "term": "AOD",
        "definition": "Analysis Object Data — reduced event content.",
        "related": ["MiniAOD", "NanoAOD"],
    },
}


@pytest.fixture
def _patch_get_json():
    with patch(
        "cernopendata_mcp.tools.glossary.get_json",
        new_callable=AsyncMock,
    ) as mock:
        yield mock


@pytest.mark.usefixtures("_patch_get_json")
class TestListGlossary:
    async def test_summarises_entries(
        self, _patch_get_json: AsyncMock, mock_ctx: MagicMock,
    ) -> None:
        _patch_get_json.return_value = _SAMPLE_LIST_RESPONSE
        from cernopendata_mcp.tools.glossary import register
        tools = capture_tools(register)

        result = await tools["cod_list_glossary"](q="aod", ctx=mock_ctx)
        data = json.loads(result)

        assert data["total"] == 3
        assert data["returned"] == 3
        assert data["page"] == 1
        assert data["size"] == 50  # default
        terms = {e["term"] for e in data["entries"]}
        assert terms == {"AOD", "DAS path", "GenSim"}
        # Fallback fields are reflected in short_definition.
        gensim = next(e for e in data["entries"] if e["term"] == "GenSim")
        assert gensim["short_definition"] == "Generator + Simulation step."

    async def test_passes_query_params(
        self, _patch_get_json: AsyncMock, mock_ctx: MagicMock,
    ) -> None:
        _patch_get_json.return_value = _SAMPLE_LIST_RESPONSE
        from cernopendata_mcp.tools.glossary import register
        tools = capture_tools(register)

        await tools["cod_list_glossary"](
            q="higgs", page=3, size=25, ctx=mock_ctx,
        )
        kwargs = _patch_get_json.call_args.kwargs
        params = kwargs["params"]
        assert params["q"] == "higgs"
        assert params["page"] == 3
        assert params["size"] == 25
        # First positional arg is the path.
        args = _patch_get_json.call_args.args
        assert args[1] == "/glossary"

    async def test_size_is_clamped(
        self, _patch_get_json: AsyncMock, mock_ctx: MagicMock,
    ) -> None:
        _patch_get_json.return_value = _SAMPLE_LIST_RESPONSE
        from cernopendata_mcp.tools.glossary import register
        tools = capture_tools(register)

        await tools["cod_list_glossary"](size=5000, ctx=mock_ctx)
        assert _patch_get_json.call_args.kwargs["params"]["size"] == 200

    async def test_handles_flat_total(
        self, _patch_get_json: AsyncMock, mock_ctx: MagicMock,
    ) -> None:
        _patch_get_json.return_value = {
            "hits": {"total": 4, "hits": []},
        }
        from cernopendata_mcp.tools.glossary import register
        tools = capture_tools(register)

        result = await tools["cod_list_glossary"](ctx=mock_ctx)
        data = json.loads(result)
        assert data["total"] == 4
        assert data["returned"] == 0

    async def test_error_returns_recovery(
        self, _patch_get_json: AsyncMock, mock_ctx: MagicMock,
    ) -> None:
        _patch_get_json.side_effect = RuntimeError("boom")
        from cernopendata_mcp.tools.glossary import register
        tools = capture_tools(register)

        result = await tools["cod_list_glossary"](q="x", ctx=mock_ctx)
        assert "Error: boom" in result
        assert "Recovery steps" in result
        assert "cod_get_glossary_term" in result


@pytest.mark.usefixtures("_patch_get_json")
class TestGetGlossaryTerm:
    async def test_returns_full_payload(
        self, _patch_get_json: AsyncMock, mock_ctx: MagicMock,
    ) -> None:
        _patch_get_json.return_value = _SAMPLE_TERM_RESPONSE
        from cernopendata_mcp.tools.glossary import register
        tools = capture_tools(register)

        result = await tools["cod_get_glossary_term"](
            term_id="aod", ctx=mock_ctx,
        )
        data = json.loads(result)
        assert data["id"] == "aod"
        assert data["metadata"]["term"] == "AOD"
        # Called the right endpoint.
        args = _patch_get_json.call_args.args
        assert args[1] == "/glossary/aod"

    async def test_error_returns_recovery(
        self, _patch_get_json: AsyncMock, mock_ctx: MagicMock,
    ) -> None:
        _patch_get_json.side_effect = RuntimeError("not found")
        from cernopendata_mcp.tools.glossary import register
        tools = capture_tools(register)

        result = await tools["cod_get_glossary_term"](
            term_id="bogus", ctx=mock_ctx,
        )
        assert "not found" in result
        assert "Recovery steps" in result
        assert "cod_list_glossary" in result
