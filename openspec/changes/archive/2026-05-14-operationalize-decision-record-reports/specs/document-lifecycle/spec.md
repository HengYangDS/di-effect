# Delta for Document Lifecycle

---

## MODIFIED Requirements

### Requirement: Decision Record Family Governance

ADR and DEC decision-record families MUST use one shared family contract for governed layout,
generated artifact placement, and quality-gate coverage.

#### Scenario: decision family registry is the machine contract

- GIVEN ADR and DEC decision-record families are governed under `docs/`
- WHEN tooling resolves family roots, metadata order, template paths, generated artifact paths,
  authority terms, forbidden fields, or cross-family reference roles
- THEN it MUST resolve them from `docs/_meta/decision_families.toml`
- AND `di-effect docs check quality decision-family-symmetry` MUST fail when the tracked registry is
  missing, malformed, or no longer declares the canonical ADR and DEC family set

#### Scenario: decision artifacts refresh through the decision command surface

- GIVEN ADR or DEC primary records have changed
- WHEN a maintainer runs `di-effect docs decision refresh`
- THEN generated ADR/DEC indexes and dependency maps MUST synchronize from the shared family
  contract
- AND `docs/_meta/decision_record_manifest.json` MUST synchronize as a machine-readable projection
  of the tracked family registry and primary record metadata
- AND `di-effect docs decision refresh --check` MUST validate the same generated artifacts without
  rewriting files

### Requirement: Decision Record Automation

ADR and DEC governance MUST derive navigational and machine-readable decision artifacts from primary
records and the tracked decision-family registry, MUST keep decision update mechanics under one
authoring command surface, and MUST keep documentation quality checks read-only unless a check
explicitly operates on derived artifacts.

#### Scenario: decision authoring exposes complete lifecycle commands

- GIVEN an operator needs to create, supersede, archive, refresh, audit, or trace ADR/DEC records
- WHEN the operator uses the canonical decision authoring surface
- THEN `di-effect docs decision create` MUST create primary records from the shared ADR/DEC schema
- AND `di-effect docs decision supersede` MUST update the supersession graph and archive the old
  record in one operation
- AND `di-effect docs decision archive` MUST move only already-superseded records
- AND `di-effect docs decision refresh` MUST synchronize generated ADR/DEC indexes and dependency
  maps
- AND `di-effect docs decision check` MUST run the complete ADR/DEC gate bundle without requiring
  callers to remember each individual quality command
- AND `di-effect docs decision report` MUST emit a read-only closeout report over decision records,
  generated-artifact drift, graph edges, governance docs, and required gate commands
- AND `di-effect docs decision trace` MUST emit a read-only filtered graph report

#### Scenario: decision closeout report is read-only

- GIVEN ADR and DEC primary records and generated decision artifacts exist
- WHEN `di-effect docs decision report` runs
- THEN the report MUST summarize primary record counts, graph edge counts, generated artifact drift,
  artifact findings, governance documents, and the ADR/DEC closeout gate bundle
- AND the command MUST fail when generated decision artifacts are stale or artifact planning reports
  findings
- AND the command MUST NOT mutate primary records or generated artifacts

#### Scenario: decision graph trace is queryable

- GIVEN ADR and DEC primary records and generated graph edges exist
- WHEN `di-effect docs decision trace` runs with record, package, process-surface, edge-type, or
  target-substring filters
- THEN the command MUST report matching graph edges with source, target, surface, edge type, and
  role
- AND empty matches or invalid limits MUST fail as actionable diagnostics
- AND the command MUST NOT mutate primary records or generated artifacts
