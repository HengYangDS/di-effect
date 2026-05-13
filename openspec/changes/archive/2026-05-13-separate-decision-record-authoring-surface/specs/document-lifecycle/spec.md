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
