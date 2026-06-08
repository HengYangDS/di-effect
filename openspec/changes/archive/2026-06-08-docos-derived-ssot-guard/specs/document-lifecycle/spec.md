## MODIFIED Requirements

### Requirement: DocOS Semantic Audit Is Repeatable Derived Governance

DocOS semantic audit evidence MUST be reproducible through a governance command that composes
existing registry, fact-ledger, freshness, uniqueness, and relation facts without becoming a new
authority.

#### Scenario: semantic audit rejects derived source-of-truth claims

- GIVEN a DocOS registry row is a generated view or declares `authority = "derived"`
- AND the same row declares `source_of_truth = true`
- WHEN `di-effect docs check governance semantic-audit` runs
- THEN the check MUST fail with the registry path and the contradictory source-of-truth claim
- AND maintainers MUST repair the row by moving current authority to an owner surface or marking the
  generated/derived row as non-authoritative
