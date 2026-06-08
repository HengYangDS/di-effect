## MODIFIED Requirements

### Requirement: DocOS Fact Ledger Projects Registry Truth

DocOS artifact generation MUST provide a generated fact ledger that projects registry-owned document
facts for cleanup and governance review without becoming a second source of truth.

#### Scenario: generated fact ledger remains synchronized before publication

- GIVEN tracked generated documentation artifacts change size or metadata
- WHEN protected branch pre-push validates DocOS control artifacts
- THEN `docs/_meta/fact_ledger.json` MUST match the output of `di-effect docs artifacts control`
- AND protected branch publication MUST fail until the tracked fact ledger projection is
  synchronized
