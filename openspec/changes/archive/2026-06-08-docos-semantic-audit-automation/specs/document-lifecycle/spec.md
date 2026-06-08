# document-lifecycle Delta

## ADDED Requirements

### Requirement: DocOS Semantic Audit Is Repeatable Derived Governance

DocOS semantic audit evidence MUST be reproducible through a governance command that composes
existing registry, fact-ledger, freshness, uniqueness, and relation facts without becoming a new
authority.

#### Scenario: semantic audit report reuses fact owners

- GIVEN a maintainer needs the current DocOS cleanup state
- WHEN `di-effect docs check governance semantic-audit` runs
- THEN it MUST derive registry identity facts from the registry/catalog owner
- AND it MUST derive relation findings from relation-integrity and fact-ledger owners
- AND it MUST derive archive-candidate facts from the existing freshness runtime
- AND it MUST emit a derived report that names those owner surfaces

#### Scenario: semantic audit check fails on actionable findings

- GIVEN the semantic audit detects missing documents, relation violations, duplicate identity, or
  freshness candidates
- WHEN the command completes
- THEN it MUST return a failing check result
- AND it MUST preserve the source finding category so the maintainer can route repair to the owning
  surface
