# Delta for Document Lifecycle

---

## MODIFIED Requirements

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
