"""CERN Open Data reference documentation embedded as MCP resources and instructions."""

from __future__ import annotations

CERN_OPEN_DATA_GUIDE = """\
# CERN Open Data — Quick Reference

The CERN Open Data portal (https://opendata.cern.ch) publishes research
and education datasets released by the LHC experiments and earlier CERN
experiments. Each item is an Invenio **record** identified by a numeric
**record ID** (recid) and, usually, a DOI.

## Identifying a record

Any of three natural identifiers can be used:
- `recid` — numeric record ID, e.g. `1` or `12345`.
- `doi` — Digital Object Identifier, e.g. `10.7483/OPENDATA.CMS.ABCD.1234`.
- `title` — exact record title (no wildcards).

Records are retrieved via the API at `/api/records/<recid>`.

## Experiments

Records are associated with a CERN experiment (the `experiment` field):
- **ATLAS** — LHC general-purpose
- **CMS** — LHC general-purpose
- **LHCb** — LHC b-physics
- **ALICE** — LHC heavy-ion
- **OPERA** — neutrino oscillation (SPS)

## Record types

The `type.primary` field classifies records; common values:
- `Dataset` — a collider dataset (AOD/MiniAOD/NanoAOD etc.)
- `Software` — analysis code, configuration, or container images
- `Documentation` — papers, analysis notes, README-style guides
- `Environment` — Docker/CVMFS environments to reproduce analyses
- `Tool` — stand-alone tools (validation, skimming, etc.)
- `Supplementaries` — auxiliary files tied to a parent record
- `Configuration`, `Workflow`, `Derived Dataset`, `Simulated Dataset`
- `Collision` / `Simulated` under `collision_type`

## Collections

Records are organised into collections under `collections`. Examples:
- `CMS-Primary-Datasets-2011`
- `ATLAS-Derived-Datasets`
- `LHCb-Simulated-Datasets`

## Keywords

Free-form physics keywords appear in the `keywords` field (e.g. `electron`,
`jet`, `Higgs`, `minimum bias`, `education`).

## File indexes

A record's `files` list often contains **file-index files** rather than
the data files themselves. A file-index is a `.txt` or `.json` file whose
body lists the real data file URIs. The `cernopendata-client` searcher
expands these when `expand=True` (default), so a single call returns the
actual data URIs ready for streaming or download.

## Protocols

File URIs can be returned in two protocols:
- `http` — served over HTTPS from `https://opendata.cern.ch/eos/...`,
  suitable for web download and many batch systems.
- `xrootd` — `root://eospublic.cern.ch//eos/...`, suitable for direct
  streaming with ROOT, `uproot`, `coffea`, etc.

## Downloads

**This MCP server does not download files.** It surfaces URIs, sizes, and
checksums so an agent can reason about a record and hand URIs off to a
data-access layer (curl, xrdcp, uproot, etc.).

## Directory listing (optional, XRootD)

The EOSPUBLIC filesystem at `root://eospublic.cern.ch/` can be listed
directly when the XRootD Python bindings are installed. This is useful
when a record's files are stored as a directory tree (e.g. nanoAOD
campaigns split into many subdirectories). Install with:

    pip install "cernopendata-mcp[xrootd]"

If the bindings are missing, the directory tool remains registered but
returns an instructive "not available" message.
"""

RECORD_FIELDS_REFERENCE = """\
# CERN Open Data Record Fields

The JSON returned by `/api/records/<recid>` (and by `cod_get_record`)
follows the Invenio schema used by the CERN Open Data portal. Field
availability varies by record type — not every record has every field.

## Core identification
- `recid` — numeric record ID
- `doi` — Digital Object Identifier
- `title` — human-readable title
- `type.primary` / `type.secondary` — record classification
- `experiment` — e.g. `CMS`, `ATLAS`, `LHCb`, `ALICE`, `OPERA`
- `collaboration.name` — collaboration issuing the record
- `publisher`, `date_created`, `date_published`, `date_reprocessed`

## Descriptive fields
- `abstract.description` — long-form description
- `description` — short description (some records)
- `keywords` — list of physics keywords
- `categories` — physics categories
- `collections` — parent collections this record belongs to
- `license.attribution` — license text (typically CC0)

## Provenance
- `accelerator` — e.g. `CERN-LHC`
- `collision_information.energy`, `collision_information.type`
- `run_period` — data-taking year(s)
- `generator.names`, `generator.global_tag`, `generator.parameters`
- `software.name`, `software.version`, `software.release`
- `pileup.description`, `pileup.links`

## Files and access
- `files` — list of file objects (or file-index references). Each entry
  typically has `uri`, `size`, `checksum`, `type`, `key`.
- `distribution.formats` — data formats (AOD, MINIAOD, NANOAOD, ROOT, ...)
- `distribution.number_events` — event count
- `distribution.number_files` — file count

## Cross-references
- `relations.title`, `relations.recid`, `relations.type` — linked records
  (parent, child, supplementary, software)
- `links.self` — the API URL of this record

## Typical analysis fields
- `methodology.description` — how the sample was produced
- `usage.description`, `usage.links` — how to use the data
- `validation` — validation pointers
- `system_details` — DAS path, global tag, conditions

Use `cod_get_metadata(recid)` for a compact projection of the most
commonly useful fields; use `cod_get_record(recid)` for the full JSON.
"""
