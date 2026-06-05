# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: status report projects external mechanism coverage

- GIVEN the harness surface map declares external reference rows with bounded `mechanism_facets` and
  `repo_projection_refs`
- WHEN the read-only harness status report is built
- THEN the JSON report MUST include `external_mechanism_coverage` grouped by mechanism facet
- AND each coverage row MUST project the external reference ids and repo projection refs that carry
  that facet
- AND the human-readable summary MUST include the external mechanism facet count
- AND the JSON report schema version MUST be `2`
