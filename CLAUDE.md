# cernopendata-mcp — Contributor Guide

## Architecture

```
LLM <--MCP/stdio|HTTP--> cernopendata-mcp serve <--HTTPS/XRootD--> opendata.cern.ch
                               |
                               +-- cernopendata-client (Python lib, pip dep)
```

The MCP server is a thin async wrapper around `cernopendata-client`.
Tools call library functions via `_run_sync()` (which uses
`asyncio.to_thread()`) to keep the MCP event loop responsive.

## Project Layout

```
src/cernopendata_mcp/
├── __init__.py           # Package version
├── cli.py                # argparse CLI: `cernopendata-mcp serve`
├── server.py             # FastMCP setup, lifespan, DEFAULT_SERVER
├── nomenclature.py       # Reference docs (embedded in instructions + resources)
├── resources.py          # MCP resource registration
└── tools/
    ├── __init__.py
    ├── _helpers.py       # run_sync, format_error, identifier guards
    ├── records.py        # cod_get_record, cod_get_metadata, cod_resolve_record
    ├── files.py          # cod_list_files, cod_get_file_urls
    └── directory.py      # cod_list_directory (XRootD; optional extra)
```

## Key Conventions

### Tool Registration Pattern

Every tool module exports `register(mcp: FastMCP) -> None`. Inside it,
define tools with `@mcp.tool()`:

```python
def register(mcp: FastMCP) -> None:
    @mcp.tool()
    async def my_tool(arg: str, *, ctx: Context[Any, Any]) -> str:
        searcher = ctx.request_context.lifespan_context["searcher"]
        server = ctx.request_context.lifespan_context["default_server"]
        result = await run_sync(searcher.some_function, server=server, ...)
        return json.dumps(result, default=str)
```

### arcade.dev patterns applied

- **Recovery Guide** — use `format_error(exc, recovery=[...])` instead
  of raising. Include concrete follow-up tool calls.
- **Natural Identifier** — tools that identify a record accept `recid`,
  `doi`, or `title`; enforce exactly-one with
  `require_one_identifier(...)`.
- **Parameter Coercion** — `recid` is normalised with `coerce_recid(...)`.
- **Token-Efficient Response** — list tools return URIs only by default;
  full-detail variants (with size/checksum) are separate tools.
- **Abstraction Ladder** — `cod_get_metadata` is the compact rung above
  `cod_get_record`; `cod_list_files` is the compact rung above
  `cod_get_file_urls`.

### Error Handling

Tools return error strings — never raise:
```python
try:
    ...
except Exception as exc:  # noqa: BLE001
    return format_error(exc, recovery=[
        "next tool to try",
        "or link to a resource the LLM can read",
    ])
```

### Async / Threading

`cernopendata-client` uses blocking `requests` (and, for XRootD, blocking
C++ calls). Always wrap with:
```python
from cernopendata_mcp.tools._helpers import run_sync
result = await run_sync(searcher.some_function, ...)
```

### Lifespan Context

`server.py`'s lifespan imports `cernopendata_client.searcher` (required)
and tries to import `cernopendata_client.walker` (optional XRootD).
Tools access these via:

```python
ctx.request_context.lifespan_context["searcher"]       # always present
ctx.request_context.lifespan_context["walker"]         # None if XRootD missing
ctx.request_context.lifespan_context["default_server"] # CERN Open Data URL
```

When `walker is None`, `cod_list_directory` returns an instructive
"install the xrootd extra" recovery message. The server still starts.

## Adding a New Tool

1. Create `src/cernopendata_mcp/tools/my_module.py` with a
   `register(mcp)` function.
2. Import and register in `server.py`:
   ```python
   from cernopendata_mcp.tools import my_module
   for _module in [records, files, directory, my_module]:
   ```
3. Add tests in `tests/test_tools_my_module.py`.
4. Run `pixi run check`.

## Build & Test

```bash
pixi run test          # Quick tests (mocked, no network)
pixi run test-cov      # With coverage
pixi run lint          # Pre-commit + pylint
pixi run check         # Lint + test
pixi run check-all     # Lint + all tests with coverage
```

## Relationship to cernopendata-client

This server depends on `cernopendata-client>=0.4` as a pip dependency.
The library handles all HTTP communication, file-index expansion, and
XRootD interactions. The MCP layer only:
- Wraps sync calls with `asyncio.to_thread`
- Serializes results to JSON strings
- Shapes responses (compact vs verbose)
- Provides MCP-specific docstrings
- Exposes reference docs as MCP resources

When `cernopendata-client` adds new public functions, add corresponding
tool wrappers here. Non-breaking additions propagate automatically.
