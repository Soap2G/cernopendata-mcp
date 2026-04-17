"""MCP resources exposing CERN Open Data documentation to the LLM."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP  # noqa: TC002

from cernopendata_mcp.nomenclature import (
    CERN_OPEN_DATA_GUIDE,
    RECORD_FIELDS_REFERENCE,
)


def register(mcp: FastMCP) -> None:
    """Register documentation resources with the MCP server."""

    @mcp.resource(
        "cernopendata://guide",
        name="CERN Open Data Guide",
        description=(
            "Quick reference for the CERN Open Data portal: how records are "
            "identified (recid, DOI, title), experiments, record types, "
            "collections, keywords, file-index expansion, URI protocols, "
            "and the optional XRootD directory-listing feature."
        ),
        mime_type="text/plain",
    )
    def get_cern_open_data_guide() -> str:
        return CERN_OPEN_DATA_GUIDE

    @mcp.resource(
        "cernopendata://record-fields",
        name="CERN Open Data Record Fields Reference",
        description=(
            "Reference for the JSON fields returned by the Invenio record API: "
            "core identification, descriptive fields, provenance, files and "
            "access, cross-references, and analysis-oriented fields. Useful "
            "for deciding what `field` to pass to cod_get_metadata."
        ),
        mime_type="text/plain",
    )
    def get_record_fields_reference() -> str:
        return RECORD_FIELDS_REFERENCE
