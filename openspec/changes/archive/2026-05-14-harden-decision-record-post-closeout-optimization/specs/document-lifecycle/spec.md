# Delta for Document Lifecycle

---

## MODIFIED Requirements

### Requirement: Decision Record Automation

ADR and DEC governance MUST derive navigational decision artifacts from primary records, MUST keep
decision update mechanics under one authoring command surface, and MUST keep documentation quality
checks read-only unless a check explicitly operates on derived artifacts.

#### Scenario: decision metadata order is enforced on primary records

- GIVEN ADR and DEC primary records exist under `docs/adr/accepted`, `docs/adr/archive`,
  `docs/dec/accepted`, and `docs/dec/archive`
- WHEN `di-effect docs check quality adr-metadata` or `di-effect docs check quality dec-metadata`
  runs
- THEN the first body metadata block after the H1 MUST appear in canonical family order
- AND existing primary records MUST be normalized without changing decision versions, decision
  dates, or ledger history

#### Scenario: decision graph exposes review lenses

- GIVEN ADR and DEC primary records and implementation-link registries exist
- WHEN `di-effect docs check quality decision-artifacts --update-derived` runs
- THEN `docs/_generated/decision-graph.md` MUST include generated review lenses
- AND those lenses MUST group the derived graph by authority family, package targets, process
  surfaces, and supersession movement
- AND the lenses MUST remain derived projections rather than primary authority

#### Scenario: decision authoring reports precheck summaries

- GIVEN an operator invokes `di-effect docs decision create`, `update`, or `refresh`
- WHEN the command validates or plans a local text transaction
- THEN terminal output MUST summarize the prechecked record path, version transition or artifact
  kinds, and planned file count where applicable
- AND dry-run output MUST report the planned text transaction without writing primary records or
  generated artifacts

### Requirement: Decision Record Family Governance

ADR and DEC decision-record families MUST use one shared family contract for governed layout,
generated artifact placement, and quality-gate coverage.

#### Scenario: governance closeout documents stay consistent

- GIVEN the ADR/DEC closeout plan declares that no correctness backlog remains
- WHEN `di-effect docs check quality decision-family-symmetry` validates the repository
- THEN the active system audit MUST NOT expose a residual-watch-item section as an active backlog
- AND the closeout plan MUST describe completed local closeout state rather than pre-closeout
  instructions
