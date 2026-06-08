## ADDED Requirements

### Requirement: Agent Manifest Exposes Machine Documentation

Agent-facing manifests MUST expose registered machine documents and sidecar-described machine
surfaces so agents can discover contracts without prose search.

#### Scenario: sidecar machine docs enter the manifest

- GIVEN a tracked machine document has a sibling `.meta.toml` declaring `doc_type` and `schema_ref`
- WHEN `docs/_meta/agent_manifest.json` is generated
- THEN the machine document MUST appear in `machine_docs`
- AND the entry MUST include path, meta path, doc type, schema ref, existence, and available
  authority metadata
- AND unresolved subject identity MUST be explicit rather than silently omitted

#### Scenario: policy and capability machine docs enter the manifest

- GIVEN tracked policy TOML, MCP TOML, docs metadata TOML, or OpenSpec capability TOML files exist
- WHEN the agent manifest is generated
- THEN matching machine documents SHOULD appear in `machine_docs`
- AND generated manifest rows MUST identify whether they were discovered from registry metadata,
  sidecar metadata, stable paths, or known machine-document globs

### Requirement: Agent Queries Prefer Subject Closure Facts

Agent-facing MCP lookups MUST prefer structured subject closure facts before falling back to
Markdown search.

#### Scenario: subject closure MCP tools read generated facts

- GIVEN `docs/_meta/fact_ledger.json` contains `subject_closures`
- WHEN an agent asks for subject, authority, proof, or context facts
- THEN MCP tools MUST read from the generated ledger
- AND the tools MUST NOT compute a parallel authority model from prose
- AND free-text SSOT search MAY remain available only as a fallback
