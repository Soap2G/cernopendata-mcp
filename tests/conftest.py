from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest


@pytest.fixture
def mock_searcher() -> MagicMock:
    """Return a MagicMock that mimics cernopendata_client.searcher."""
    searcher = MagicMock()

    searcher.get_recid.return_value = 12345
    searcher.get_record_as_json.return_value = {
        "metadata": {
            "recid": 12345,
            "doi": "10.7483/OPENDATA.CMS.ABCD.1234",
            "title": "Example CMS primary dataset",
            "type": {"primary": "Dataset", "secondary": ["Collision"]},
            "experiment": "CMS",
            "collaboration": {"name": "CMS"},
            "collections": ["CMS-Primary-Datasets-2011"],
            "keywords": ["electron", "jet"],
            "categories": ["Physics"],
            "abstract": {"description": "An example dataset."},
            "date_created": "2011-01-01",
            "date_published": "2014-01-01",
            "collision_information": {"energy": "7TeV", "type": "pp"},
            "accelerator": "CERN-LHC",
            "distribution": {"formats": ["AOD"], "number_events": 1000},
            "license": {"attribution": "CC0"},
            "run_period": ["2011"],
        }
    }
    searcher.get_files_list.return_value = [
        ("http://opendata.cern.ch/record/12345/file1.root", 10_000, "adler32:abcd"),
        ("http://opendata.cern.ch/record/12345/file2.root", 20_000, "adler32:beef"),
    ]

    return searcher


@pytest.fixture
def mock_walker() -> MagicMock:
    """Return a MagicMock that mimics cernopendata_client.walker."""
    walker = MagicMock()
    walker.get_list_directory.return_value = [
        "/eos/opendata/cms/Run2011A/Jet/AOD/12Oct2013-v1/20000/file1.root",
        "/eos/opendata/cms/Run2011A/Jet/AOD/12Oct2013-v1/20000/file2.root",
    ]
    return walker


@pytest.fixture
def mock_http() -> MagicMock:
    """Return a MagicMock that stands in for the shared httpx.AsyncClient.

    Most HTTP-tool tests patch `get_json` directly (see
    _patch_get_json in each test module) so this mock exists mainly so
    the lifespan context has the right shape.
    """
    return MagicMock()


@pytest.fixture
def mock_ctx(
    mock_searcher: MagicMock,
    mock_walker: MagicMock,
    mock_http: MagicMock,
) -> MagicMock:
    """Return a mock FastMCP Context with cernopendata-client mocks in lifespan."""
    ctx: MagicMock = MagicMock()
    ctx.request_context.lifespan_context = {
        "searcher": mock_searcher,
        "walker": mock_walker,
        "default_server": "https://opendata.cern.ch",
        "api_base": "https://opendata.cern.ch/api",
        "http": mock_http,
    }
    return ctx


@pytest.fixture
def mock_ctx_no_xrootd(mock_searcher: MagicMock, mock_http: MagicMock) -> MagicMock:
    """Mock FastMCP Context with walker=None (XRootD bindings absent)."""
    ctx: MagicMock = MagicMock()
    ctx.request_context.lifespan_context = {
        "searcher": mock_searcher,
        "walker": None,
        "default_server": "https://opendata.cern.ch",
        "api_base": "https://opendata.cern.ch/api",
        "http": mock_http,
    }
    return ctx


def pytest_addoption(parser: Any) -> None:
    """Add command line options for test categories."""
    parser.addoption(
        "--runslow", action="store_true", default=False, help="run slow tests"
    )


def pytest_collection_modifyitems(config: Any, items: Any) -> None:
    """Skip tests based on command line options."""
    if not config.getoption("--runslow"):
        skip_slow = pytest.mark.skip(reason="need --runslow option to run")
        for item in items:
            if "slow" in item.keywords:
                item.add_marker(skip_slow)


def capture_tools(register_func: Any) -> dict[str, Any]:
    """Helper: capture tools registered by a register() function.

    Returns a dict keyed by tool function name.
    """
    mcp = MagicMock()
    tools: dict[str, Any] = {}

    def capture_tool() -> Any:
        def decorator(func: Any) -> Any:
            tools[func.__name__] = func
            return func
        return decorator

    mcp.tool = capture_tool
    register_func(mcp)
    return tools
