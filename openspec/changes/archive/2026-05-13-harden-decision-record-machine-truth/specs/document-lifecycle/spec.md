# Delta for Document Lifecycle

---

## MODIFIED Requirements

### Requirement: Decision Record Governance

The document lifecycle system MUST govern ADR and DEC primary records with one checked lifecycle for
metadata, semantic decision versions, canonical machine-readable frontmatter, supersession, DocOS
registry classification, and implementation-link traceability.

#### Scenario: ADR and DEC records share lifecycle checks

- GIVEN a primary ADR or DEC record under `docs/adr/accepted/`, `docs/adr/archive/`,
  `docs/dec/accepted/`, or `docs/dec/archive/`
- WHEN repository documentation quality gates validate decision records
- THEN the record MUST expose required body metadata, `Decision Version`, `Decision Change Date`,
  `Record Review Date`, and a newest-first `Decision Change Ledger`
- AND the latest `Decision Change Ledger` row MUST match `Decision Version` and
  `Decision Change Date`
- AND primary ADR and DEC frontmatter MUST expose the canonical decision-specific fields `id`,
  `kind`, `status`, `owner`, `date`, `decision_version`, `decision_changed`, `record_reviewed`,
  `summary`, `supersedes`, `superseded_by`, and `links`
- AND primary ADR and DEC frontmatter fields MUST appear in that canonical order
- AND primary ADR and DEC frontmatter MUST be followed by exactly one blank line before the H1
- AND frontmatter `date`, `decision_version`, `decision_changed`, and `record_reviewed` MUST match
  body metadata
- AND frontmatter `supersedes` and `superseded_by` MUST normalize to the same decision IDs as body
  metadata
- AND primary ADR and DEC frontmatter MUST reject old generic DocOS primary headers such as
  `Status`, `Date`, or `updated`

#### Scenario: supersession is graph-checked

- GIVEN an accepted decision record supersedes another decision record
- WHEN decision integrity validation runs
- THEN every `Supersedes` edge MUST reference an existing superseded record
- AND every superseded record MUST declare the reverse `Superseded By` edge
- AND the supersession graph MUST NOT contain cycles

#### Scenario: DocOS registry reflects decision metadata

- GIVEN a primary ADR or DEC record is synchronized into `docs/_meta/registry.toml`
- WHEN DocOS registry synchronization runs
- THEN the registry row MUST use type `decision`
- AND the registry domain MUST match the record family
- AND the registry status MUST match the decision-record body metadata
- AND the registry row MUST include required extended schema fields for catalog and portal
  projections

#### Scenario: implementation links are bidirectional

- GIVEN an accepted ADR or DEC binds concrete packages, tools, specs, configs, or operational
  directories
- WHEN decision implementation-link validation runs
- THEN the decision-to-implementation table MUST include that decision
- AND each implementation path MUST have a reverse row that references the same decision
- AND the reverse implementation-link table MUST be generated from the forward table in canonical
  path order
- AND the authored forward row MUST include concrete impact text for the listed implementation
  paths
- AND generic placeholders such as `Governs ADR-001 implementation paths.`, `Governs DEC-001
  implementation paths.`, `todo`, or `-` MUST be rejected

### Requirement: Decision Record Automation

ADR and DEC governance MUST derive navigational decision artifacts from primary records, MUST keep
decision update mechanics under one authoring command surface, and MUST keep documentation quality
checks read-only unless a check explicitly operates on derived artifacts.

#### Scenario: decision update lives on the authoring surface

- GIVEN an operator needs to record a new ADR or DEC semantic version
- WHEN the operator invokes the canonical command-plane surface
- THEN the public command MUST be `di-effect docs decision update`
- AND `di-effect docs check quality` MUST NOT expose a mutating `decision-update` subcommand
- AND the update runtime MUST live outside the documentation quality-check namespace

#### Scenario: decision update preserves historical ledger rows

- GIVEN an ADR or DEC already has a Decision Change Ledger row for the current version
- WHEN the decision update command records a new semantic version
- THEN the command MUST prepend the new row after the ledger header
- AND prior ledger rows MUST remain present below the new row
- AND generated decision artifacts MUST still refresh after the update unless explicitly disabled

#### Scenario: decision update rejects ambiguous or regressive ledger events

- GIVEN an operator invokes the decision update command
- WHEN the requested version is missing, malformed, not greater than the current version, or already
  present in the Decision Change Ledger
- THEN the command MUST fail without editing the record
- AND the command MUST also fail when change class, authority delta, or evidence is absent

#### Scenario: decision update requires a matching source version

- GIVEN an operator invokes the decision update command for an ADR or DEC
- WHEN `--from-version` is missing, malformed, or different from the record's current
  `Decision Version`
- THEN the command MUST fail without editing the record
- AND no generated decision artifact refresh MUST run

#### Scenario: decision update dry-run validates without writing

- GIVEN an operator invokes the decision update command with `--dry-run`
- WHEN all semantic update inputs are valid
- THEN the command MUST report the record path and version transition
- AND the primary record MUST remain unchanged
- AND no generated decision artifact refresh MUST run

#### Scenario: decision update rejects placeholder ledger evidence

- GIVEN an operator invokes the decision update command for an ADR or DEC
- WHEN authority delta or evidence contains only a known placeholder or generic non-evidence token
- THEN the command MUST fail before writing a Decision Change Ledger row
- AND the operator MUST provide a concrete body, spec, proof, or review artifact reference instead

#### Scenario: decision update emits canonical Markdown structure

- GIVEN an ADR or DEC primary record contains canonical frontmatter and a Decision Change Ledger
- WHEN `di-effect docs decision update` records a new semantic decision version
- THEN empty frontmatter scalar fields MUST render without trailing whitespace
- AND the generated frontmatter block MUST be separated from the H1 by one blank line
- AND the inserted Decision Change Ledger row MUST be rendered with the surrounding table in a
  consistent canonical shape
- AND prior ledger rows MUST remain present below the new latest row

#### Scenario: generated decision artifacts derive machine metadata from frontmatter

- GIVEN an ADR or DEC primary record contains canonical frontmatter and matching body metadata
- WHEN generated README indexes and dependency maps are synchronized
- THEN record status, semantic version, decision change date, and record review date MUST be derived
  from frontmatter
- AND body metadata MUST remain a validated human-readable mirror rather than the machine source
