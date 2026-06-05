# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: human status report renders external reference model evidence

- GIVEN the read-only harness status report contains external reference model rows
- WHEN `di-effect repo check governance agent-harness-status` renders the human-readable report
- THEN the human-readable report MUST include the external reference ids, observed dates, observed
  patterns, and repository decisions from the report payload
- AND it MUST include the bounded mechanism facets and repo projection refs for each external
  reference
- AND the rendering MUST remain derived from the report payload without changing JSON schema version
- AND it MUST NOT promote external reference models into repository authority
