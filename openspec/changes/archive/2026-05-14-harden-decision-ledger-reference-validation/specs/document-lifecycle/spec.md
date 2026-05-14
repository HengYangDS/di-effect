# Delta for Document Lifecycle

---

## MODIFIED Requirements

### Requirement: Decision Record Governance

The document lifecycle system MUST govern ADR and DEC primary records with one checked lifecycle for
metadata, semantic decision versions, canonical machine-readable frontmatter, supersession, DocOS
registry classification, and implementation-link traceability.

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
- AND parsed body anchors, repository paths, and repository path anchors in evidence MUST resolve
- AND external URLs MUST NOT satisfy ledger evidence
- AND existing-record validation and decision-update authoring MUST use the same generic,
  under-specific, and reference-resolution classifiers

#### Scenario: Decision ledger authority delta is specific

- GIVEN a primary ADR or DEC record under `docs/adr/accepted/`, `docs/adr/archive/`,
  `docs/dec/accepted/`, or `docs/dec/archive/`
- WHEN repository documentation quality gates validate the `Decision Change Ledger`
- THEN every Authority Delta cell MUST state the concrete ruling, boundary, enforcement, or
  generated-artifact change
- AND placeholder or maintenance-only values such as `update`, `metadata update`, `doc update`,
  `version bump`, or `record maintenance` MUST be rejected

### Requirement: Decision Record Automation

ADR and DEC governance MUST derive navigational decision artifacts from primary records, MUST keep
decision update mechanics under one authoring command surface, and MUST keep documentation quality
checks read-only unless a check explicitly operates on derived artifacts.

#### Scenario: decision update rejects placeholder ledger evidence

- GIVEN an operator invokes the decision update command for an ADR or DEC
- WHEN authority delta or evidence contains only a known placeholder, generic non-evidence token,
  broad-only body anchor, unresolved repository reference, or external URL
- THEN the command MUST fail before writing a Decision Change Ledger row
- AND the operator MUST provide a concrete body, spec, proof, registry, or review artifact reference
  instead
