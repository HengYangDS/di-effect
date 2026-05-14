# Delta for Document Lifecycle

---

## MODIFIED Requirements

### Requirement: Decision Record Governance

The document lifecycle system MUST govern ADR and DEC primary records with one checked lifecycle for
metadata, semantic decision versions, canonical machine-readable frontmatter, supersession, DocOS
registry classification, and implementation-link traceability.

#### Scenario: Decision ledger evidence is typed by change class

- GIVEN a primary ADR or DEC record under `docs/adr/accepted/`, `docs/adr/archive/`,
  `docs/dec/accepted/`, or `docs/dec/archive/`
- WHEN repository documentation quality gates validate the `Decision Change Ledger`
- THEN parsed ledger evidence references MUST be classified as `body-anchor`, `repo-path`,
  `repo-path-anchor`, `openspec-change`, `openspec-spec-scenario`, `test-proof`, or
  `registry-artifact`
- AND `Accepted` rows MUST include body evidence
- AND `Amended` and `Clarified` rows MUST include body, repository, or specification evidence
- AND `Mechanized` rows MUST include code, specification, proof, registry, generated-artifact, or
  specific non-broad body evidence
- AND `Superseded` rows MUST include supersession body or registry evidence

#### Scenario: Decision ledger authority delta follows change class

- GIVEN a primary ADR or DEC record under `docs/adr/accepted/`, `docs/adr/archive/`,
  `docs/dec/accepted/`, or `docs/dec/archive/`
- WHEN repository documentation quality gates validate the `Decision Change Ledger`
- THEN every Authority Delta cell MUST be checked against its `Change Class`
- AND `Accepted` rows MUST name the initial ruling
- AND `Amended` rows MUST name the changed ruling or boundary
- AND `Clarified` rows MUST name the precision added to the existing ruling
- AND `Mechanized` rows MUST name the enforcement, proof, or generated surface
- AND `Superseded` rows MUST name the authority transfer

### Requirement: Decision Record Automation

ADR and DEC governance MUST derive navigational decision artifacts from primary records, MUST keep
decision update mechanics under one authoring command surface, and MUST keep documentation quality
checks read-only unless a check explicitly operates on derived artifacts.

#### Scenario: decision update is a local text transaction

- GIVEN an operator invokes `di-effect docs decision update` for an ADR or DEC
- WHEN the requested semantic update is valid
- THEN the command MUST build the next primary-record text before writing
- AND it MUST validate the generated ledger row and derived artifact plan before writing
- AND it MUST apply the primary record plus generated decision artifacts through local temp-file
  replacement
- AND write failure MUST roll back already-applied text files where possible

#### Scenario: decision update dry-run emits diff without artifact writes

- GIVEN an operator invokes `di-effect docs decision update --dry-run`
- WHEN all semantic update inputs are valid
- THEN the command MUST emit the record path, version transition, and unified diff for the planned
  primary-record write
- AND the primary record MUST remain unchanged
- AND generated decision artifacts MUST NOT be written

#### Scenario: changed decision semantic diffs are guarded

- GIVEN ADR or DEC primary records changed relative to a selected Git base ref
- WHEN `di-effect docs check quality decision-version-guard` runs
- THEN review-date-only refreshes MAY pass without a ledger row
- AND new primary records MUST start at `Decision Version` `1.0` with a matching initial ledger row
- AND semantic version changes MUST advance body and frontmatter clocks together
- AND semantic version changes MUST prepend exactly one newest ledger row while preserving older
  ledger rows
- AND arbitrary ledger rewrites, version regressions, and split body/frontmatter clocks MUST fail

#### Scenario: decision create emits canonical initial records

- GIVEN an operator needs to create an ADR or DEC primary record
- WHEN the operator invokes `di-effect docs decision create`
- THEN the command MUST create canonical decision frontmatter, body metadata, and an initial `1.0`
  ledger row
- AND the command MUST allocate the next record id unless an explicit id is provided
- AND generated decision artifacts MUST refresh unless explicitly disabled
- AND `--dry-run` MUST validate and report the target path without writing

#### Scenario: generated decision graph stays derived

- GIVEN ADR and DEC primary records and implementation-link registries exist
- WHEN `di-effect docs check quality decision-artifacts --update-derived` runs
- THEN it MUST generate `docs/_generated/decision-graph.md`
- AND the graph MUST link records to supersession, decision references, implementation links,
  specification references, and evidence paths
- AND the graph MUST remain a derived projection rather than a primary authority source

#### Scenario: decision artifact families keep separate roles

- GIVEN ADR and DEC family artifacts exist
- WHEN decision artifact validation runs
- THEN README files MUST remain landing guides without generated index or dependency-map blocks
- AND record indexes MUST own generated record-list blocks
- AND dependency maps MUST own generated dependency-map blocks
- AND implementation-link registries MUST own authored forward links plus derived reverse links
- AND the generated graph MUST own cross-family traceability
