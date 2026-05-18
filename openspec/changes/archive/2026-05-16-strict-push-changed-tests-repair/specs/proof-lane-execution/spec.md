# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: Strict Push Changed Tests Preserve Result And Parser Boundaries

Strict push changed-tests lanes MUST keep process result inspection behind canonical accessors and
MUST keep tests that replace cached temporal parser dependencies isolated from subsequent tests.

#### Scenario: changed-tests repair keeps boundaries deterministic

- GIVEN a strict branch publication reaches the changed-tests fast lane
- WHEN tests exercise timed command probes or temporal parser replacement
- THEN command result fields MUST be read through canonical accessors
- AND parser replacement tests MUST clear cached parser state before subsequent temporal casts
  execute
