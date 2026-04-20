"""Tests for the record search tools."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tests.conftest import capture_tools

_SAMPLE_RECORDS_RESPONSE = {
    "hits": {
        "total": {"value": 2, "relation": "eq"},
        "hits": [
            {
                "id": "12345",
                "metadata": {
                    "recid": 12345,
                    "title": "CMS 2011 primary dataset /Jet",
                    "experiment": "CMS",
                    "type": {"primary": "Dataset"},
                    "doi": "10.7483/OPENDATA.CMS.ABCD.1234",
                    "collections": ["CMS-Primary-Datasets-2011"],
                    "date_created": "2014-11-21",
                },
            },
            {
                "id": "67890",
                "metadata": {
                    "recid": 67890,
                    "title": "ATLAS Higgs-to-four-lepton example",
                    "experiment": "ATLAS",
                    "type": {"primary": "Documentation"},
                    "doi": "10.7483/OPENDATA.ATLAS.XYZ.5678",
                    "collections": ["ATLAS-Derived-Datasets"],
                    "date_created": "2020-06-01",
                },
            },
        ],
    },
    "aggregations": {},
}

_SAMPLE_OPTIONS_RESPONSE = {
    "sort": [
        {"title": "Best match", "value": "bestmatch"},
        {"title": "Most recent", "value": "mostrecent"},
    ],
    "facets": {
        "experiment": {"title": "Experiment"},
        "type_primary": {"title": "Type"},
    },
}


@pytest.fixture
def _patch_get_json():
    with patch(
        "cernopendata_mcp.tools.search.get_json",
        new_callable=AsyncMock,
    ) as mock:
        yield mock


@pytest.mark.usefixtures("_patch_get_json")
class TestSearchRecords:
    async def test_returns_summarised_hits(
        self, _patch_get_json: AsyncMock, mock_ctx: MagicMock,
    ) -> None:
        _patch_get_json.return_value = _SAMPLE_RECORDS_RESPONSE
        from cernopendata_mcp.tools.search import register
        tools = capture_tools(register)

        result = await tools["cod_search_records"](q="higgs", ctx=mock_ctx)
        data = json.loads(result)

        assert data["total"] == 2
        assert data["returned"] == 2
        assert data["size"] == 10  # default
        assert data["page"] == 1
        assert data["sort"] == "mostrecent"
        assert {h["experiment"] for h in data["hits"]} == {"CMS", "ATLAS"}
        # Compact summary — no raw Invenio noise leaked through.
        assert "aggregations" not in result

    async def test_passes_filters_as_query_params(
        self, _patch_get_json: AsyncMock, mock_ctx: MagicMock,
    ) -> None:
        _patch_get_json.return_value = _SAMPLE_RECORDS_RESPONSE
        from cernopendata_mcp.tools.search import register
        tools = capture_tools(register)

        await tools["cod_search_records"](
            q="higgs",
            experiment="CMS",
            record_type="Dataset",
            year="2014",
            page=2,
            size=5,
            ctx=mock_ctx,
        )
        kwargs = _patch_get_json.call_args.kwargs
        params = kwargs["params"]
        assert params["q"] == "higgs"
        assert params["experiment"] == "CMS"
        assert params["type"] == "Dataset"  # mapped from record_type
        assert params["year"] == "2014"
        assert params["page"] == 2
        assert params["size"] == 5

    async def test_keywords_csv_becomes_list_for_and_matching(
        self, _patch_get_json: AsyncMock, mock_ctx: MagicMock,
    ) -> None:
        _patch_get_json.return_value = _SAMPLE_RECORDS_RESPONSE
        from cernopendata_mcp.tools.search import register
        tools = capture_tools(register)

        await tools["cod_search_records"](
            keywords="electron, jet , Higgs",
            ctx=mock_ctx,
        )
        params = _patch_get_json.call_args.kwargs["params"]
        assert params["keywords"] == ["electron", "jet", "Higgs"]

    async def test_size_is_clamped(
        self, _patch_get_json: AsyncMock, mock_ctx: MagicMock,
    ) -> None:
        _patch_get_json.return_value = _SAMPLE_RECORDS_RESPONSE
        from cernopendata_mcp.tools.search import register
        tools = capture_tools(register)

        await tools["cod_search_records"](size=500, ctx=mock_ctx)
        assert _patch_get_json.call_args.kwargs["params"]["size"] == 50

    async def test_error_returns_recovery_guide(
        self, _patch_get_json: AsyncMock, mock_ctx: MagicMock,
    ) -> None:
        _patch_get_json.side_effect = RuntimeError("boom")
        from cernopendata_mcp.tools.search import register
        tools = capture_tools(register)

        result = await tools["cod_search_records"](q="x", ctx=mock_ctx)
        assert "Error: boom" in result
        assert "Recovery steps" in result
        assert "cod_search_options" in result

    async def test_handles_flat_total(
        self, _patch_get_json: AsyncMock, mock_ctx: MagicMock,
    ) -> None:
        # Older ES responses: hits.total is an int, not {"value": N}.
        _patch_get_json.return_value = {
            "hits": {"total": 7, "hits": []},
        }
        from cernopendata_mcp.tools.search import register
        tools = capture_tools(register)

        result = await tools["cod_search_records"](ctx=mock_ctx)
        data = json.loads(result)
        assert data["total"] == 7
        assert data["returned"] == 0


@pytest.mark.usefixtures("_patch_get_json")
class TestSearchOptions:
    async def test_returns_options_payload(
        self, _patch_get_json: AsyncMock, mock_ctx: MagicMock,
    ) -> None:
        _patch_get_json.return_value = _SAMPLE_OPTIONS_RESPONSE
        from cernopendata_mcp.tools.search import register
        tools = capture_tools(register)

        result = await tools["cod_search_options"](ctx=mock_ctx)
        data = json.loads(result)
        assert "sort" in data
        assert "facets" in data

    async def test_error_returns_recovery(
        self, _patch_get_json: AsyncMock, mock_ctx: MagicMock,
    ) -> None:
        _patch_get_json.side_effect = RuntimeError("network down")
        from cernopendata_mcp.tools.search import register
        tools = capture_tools(register)

        result = await tools["cod_search_options"](ctx=mock_ctx)
        assert "network down" in result
        assert "Recovery steps" in result
