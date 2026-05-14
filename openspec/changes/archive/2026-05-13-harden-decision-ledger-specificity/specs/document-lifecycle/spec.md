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

#### Scenario: Decision ledger evidence is concrete

- GIVEN a primary ADR or DEC record under `docs/adr/accepted/`, `docs/adr/archive/`,
  `docs/dec/accepted/`, or `docs/dec/archive/`
- WHEN repository documentation quality gates validate the `Decision Change Ledger`
- THEN every evidence cell MUST identify concrete support such as a body section, OpenSpec change or
  spec, proof output, registry artifact, or review artifact
- AND generic tokens such as `Decision body`, `test`, `unit test`, `todo`, `-`, or
  `Automated metadata update.` MUST be rejected
- AND exact broad-only body anchors such as `[Decision](#decision)`, `[Context](#context)`,
  `[Summary](#summary)`, or `[Evidence](#evidence)` MUST be rejected
- AND existing-record validation and decision-update authoring MUST use the same generic and
  under-specific evidence classifiers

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
- AND the authored forward row MUST include concrete impact text for the listed implementation paths
- AND generic placeholders such as `Governs ADR-001 implementation paths.`,
  `Governs DEC-001 implementation paths.`, `todo`, or `-` MUST be rejected

### Requirement: Decision Record Automation

ADR and DEC governance MUST derive navigational decision artifacts from primary records, MUST keep
decision update mechanics under one authoring command surface, and MUST keep documentation quality
checks read-only unless a check explicitly operates on derived artifacts.

#### Scenario: decision update rejects placeholder ledger evidence

- GIVEN an operator invokes the decision update command for an ADR or DEC
- WHEN authority delta or evidence contains only a known placeholder, generic non-evidence token, or
  broad-only body anchor
- THEN the command MUST fail before writing a Decision Change Ledger row
- AND the operator MUST provide a concrete body, spec, proof, registry, or review artifact reference
  instead
