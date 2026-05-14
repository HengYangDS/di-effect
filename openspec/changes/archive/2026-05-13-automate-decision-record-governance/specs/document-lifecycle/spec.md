## ADDED Requirements

### Requirement: Decision Record Automation

ADR and DEC governance MUST derive navigational decision artifacts from primary records and MUST
keep decision update mechanics under one checked command surface.

#### Scenario: generated README and dependency-map blocks stay synchronized

- GIVEN primary ADR and DEC records contain canonical metadata and decision text
- WHEN decision artifact synchronization runs
- THEN ADR and DEC README index tables MUST be generated from primary records
- AND ADR and DEC dependency-map rows MUST be generated from record references and supersession
  edges
- AND check mode MUST fail when generated blocks drift from source records

#### Scenario: implementation-link impact is authored

- GIVEN an accepted ADR or DEC binds implementation paths
- WHEN implementation-link validation runs
- THEN each forward decision-to-implementation row MUST include non-empty impact text
- AND derived reverse implementation rows MUST continue to be generated only from authored forward
  path bindings

#### Scenario: ADR frontmatter matches decision metadata

- GIVEN a primary ADR record is checked
- WHEN ADR metadata validation runs
- THEN frontmatter MUST include the same decision-specific fields required for DEC records
- AND frontmatter `decision_version`, `decision_changed`, and `record_reviewed` MUST match body
  metadata

#### Scenario: decision update CLI updates one authority slice

- GIVEN an operator updates a decision record through the decision update CLI
- WHEN the command succeeds
- THEN body `Decision Version`, `Decision Change Date`, `Record Review Date`, frontmatter
  projection, and latest `Decision Change Ledger` row MUST be aligned
- AND derived decision artifacts MUST be refreshed
