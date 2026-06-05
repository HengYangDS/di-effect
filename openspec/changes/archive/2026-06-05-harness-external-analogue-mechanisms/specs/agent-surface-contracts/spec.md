# Spec

---

## MODIFIED Requirements

### Requirement: Agent Harness Surface Maps Stay Bounded To Tao Layers

Agent-facing harness analysis MUST expose a bounded surface map that classifies repository harness
surfaces by Tao layer and authority axis, names the canonical repository paths for each surface, and
keeps external harness analogues as reference evidence rather than repository authority. The
machine-readable authority map MUST name normative authority references as authority references, not
as owner fields.

#### Scenario: external harness references remain evidence

- GIVEN the harness map cites external projects or protocols such as OpenSpec upstream, Spec Kit,
  Superpowers, or MCP
- WHEN those references are used in repository analysis
- THEN they MUST remain evidence or comparison models
- AND they MUST name bounded mechanism facets that explain the harness pattern being absorbed
- AND they MUST name repo-local projection refs where that mechanism is represented
- AND they MUST NOT become repository authority without a separate governed transition

#### Scenario: external harness references carry observed dates

- GIVEN the harness map cites external projects or protocols such as OpenSpec upstream, Spec Kit,
  Superpowers, or MCP
- WHEN `di-effect repo check governance agent-harness` validates those references
- THEN each external reference row MUST carry an `observed_date`
- AND the observed date MUST use `YYYY-MM-DD`
- AND each external reference row MUST carry non-empty bounded `mechanism_facets`
- AND each external reference row MUST carry non-empty `repo_projection_refs` to map fields or
  repository artifacts
- AND the check MUST NOT fetch remote references during local validation

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: status report emits machine JSON

- GIVEN `docs/_meta/agent_harness_surface_map.json` declares residue status rows
- WHEN `di-effect repo check governance agent-harness-status --json` runs
- THEN the command MUST emit one JSON document with source map ref, authority refs, summary, surface
  family projections, external reference projections, residue status rows, open residue rows, and
  validation issues
- AND the JSON report status MUST be `open_residue` when the source map is valid and at least one
  residue row remains open
