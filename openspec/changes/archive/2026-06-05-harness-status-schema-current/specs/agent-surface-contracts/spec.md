# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: status report schema assertions stay current

- GIVEN the formal `agent-surface-contracts` specification contains agent harness status-report
  schema-version assertions
- WHEN the status-report implementation publishes a new schema version
- THEN every formal status-report schema-version assertion MUST name the current implementation
  schema version
- AND stale older schema-version assertions MUST fail focused governance tests before closeout
