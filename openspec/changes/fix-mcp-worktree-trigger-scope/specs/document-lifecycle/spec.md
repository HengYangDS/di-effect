## ADDED Requirements

### Requirement: Decision Tests Use Registry-Backed Families

Decision-record tests that create temporary ADR or DEC repositories MUST seed the tracked
decision-family registry before exercising discovery, authoring, integrity, or boundary checks.

#### Scenario: temporary decision repository matches production discovery

- GIVEN a test creates temporary ADR or DEC records outside the repository fixture
- WHEN the test runs registry-backed decision discovery or quality checks
- THEN the test MUST seed the decision-family registry for the temporary root
- AND the test MUST NOT rely on implicit directory discovery that production no longer accepts

### Requirement: Decision Version Guard Allows Evidence-Only Reference Repair

Decision version guarding MUST continue to block historical ledger semantic rewrites, but it MAY
allow maintenance edits that only update a ledger row evidence reference after a canonical
repository path moves.

#### Scenario: evidence path moves without semantic ledger changes

- GIVEN a decision ledger row already exists
- AND a code refactor moves the repository evidence path for that row
- WHEN maintainers update only the evidence cell for that ledger row
- THEN the decision version guard MUST allow the edit without requiring a semantic version bump
- AND decision integrity MUST still reject the edit if the new evidence reference does not resolve

#### Scenario: historical semantics remain protected

- GIVEN a decision ledger row already exists
- WHEN maintainers change the row version, date, change class, authority delta, impact, or order
- THEN the decision version guard MUST keep requiring the canonical decision-update transaction
