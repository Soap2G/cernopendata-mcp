# cernopendata-mcp

MCP Server for the [CERN Open Data portal](https://opendata.cern.ch).

This server wraps [`cernopendata-client`](https://github.com/cernopendata/cernopendata-client)
as an [MCP (Model Context Protocol)](https://modelcontextprotocol.io/) server,
letting LLMs discover and query records from the CERN Open Data portal
across the LHC experiments (ATLAS, CMS, LHCb, ALICE) and earlier CERN
experiments (OPERA).

> **Read-only by design.** This server surfaces metadata and file URIs so
> an agent can reason about records. It does **not** download files — the
> caller hands URIs off to a dedicated transfer tool (curl, xrdcp,
> uproot, etc.).

## Architecture

```
LLM <--MCP/stdio|HTTP--> cernopendata-mcp serve <--HTTPS/XRootD--> opendata.cern.ch
                               |
                               +-- cernopendata-client (pip dep)
```

## Installation

```bash
pip install cernopendata-mcp
```

With the optional XRootD extra (enables `cod_list_directory`):

```bash
pip install "cernopendata-mcp[xrootd]"
```

Or with pixi:

```bash
pixi install
```

## Usage

### As an MCP server

```bash
cernopendata-mcp serve
```

Point at a different server (e.g. a local Invenio dev instance):

```bash
cernopendata-mcp serve --server http://localhost:5000
```

### Claude Desktop configuration

Add to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "cern-open-data": {
      "command": "cernopendata-mcp",
      "args": ["serve"]
    }
  }
}
```

## Available Tools

| Tool | Description |
|------|-------------|
| `cod_search_records` | Free-text + faceted search over portal records (primary discovery entrypoint) |
| `cod_search_options` | Live facet / sort / filter surface for `cod_search_records` |
| `cod_get_record` | Fetch the full JSON for a record (by recid / doi / title) |
| `cod_get_metadata` | Compact metadata projection; pass `field` for a single field |
| `cod_resolve_record` | Resolve a DOI or exact title to a numeric `recid` |
| `cod_list_files` | List data file URIs (token-efficient) |
| `cod_get_file_urls` | File URIs with size and checksum (for transfer planning) |
| `cod_list_directory` | Browse EOSPUBLIC directories via XRootD (optional extra) |
| `cod_list_glossary` | Browse / search the portal's HEP glossary (AOD, DAS path, …) |
| `cod_get_glossary_term` | Fetch the full definition of a single glossary entry |

## Available Resources

| URI | Description |
|-----|-------------|
| `cernopendata://guide` | Quick reference for CERN Open Data concepts |
| `cernopendata://record-fields` | Record JSON fields reference |

## Design principles (arcade.dev patterns)

The tools are written to follow the
[arcade.dev patterns for LLM tools](https://www.arcade.dev/patterns):

- **Natural Identifier** — `recid`, `doi`, and `title` are all accepted
  and mutually exclusive; the server enforces "exactly one".
- **Parameter Coercion** — `recid` accepts `int` or `str`; file-tool
  responses accept tuple / dict / str shapes from the upstream client.
- **Response Shaper / Token-Efficient Response** — `cod_get_metadata`
  returns a curated subset; `cod_list_files` returns URIs only.
  `cod_get_record` and `cod_get_file_urls` are the full-detail
  counterparts one rung up the **Abstraction Ladder**.
- **Recovery Guide** — every error returns a formatted string listing
  the next tools to call, not a raw traceback.
- **Graceful Degradation** — XRootD is optional; the directory tool
  still registers but reports how to install the extra if missing.

## Development

```bash
# Run tests
pixi run test

# Run linting
pixi run lint

# Run all checks
pixi run check-all
```

## Keeping in sync with cernopendata-client

This server depends on `cernopendata-client` as a pip dependency. When
the upstream library is updated:

1. **Non-breaking changes** (new fields, new records): work automatically.
2. **New functions**: add a new tool module or extend an existing one,
   register it in `server.py`.
3. **Breaking changes** (renamed/removed functions, changed signatures):
   update the affected tool modules, bump the version pin in
   `pyproject.toml`.

## License

GPL-3.0-or-later (matching upstream `cernopendata-client`).
