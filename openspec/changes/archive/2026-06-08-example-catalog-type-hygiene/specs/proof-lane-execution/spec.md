## ADDED Requirements

### Requirement: Proof Catalog Helpers Reject Stale Mypy Suppressions

Proof-owned example catalog helpers MUST remove stale mypy suppressions when the typed call surface
no longer produces the suppressed finding.

#### Scenario: stale example catalog suppression is removed

- GIVEN the broad fast-cached policy lane runs mypy across proof-owned example catalog helpers
- WHEN mypy reports an unused `type: ignore` suppression in an example catalog helper
- THEN the stale suppression MUST be removed
- AND the helper call MUST continue to pass the canonical mypy lane without adding an alias wrapper
  or broadening the helper contract
