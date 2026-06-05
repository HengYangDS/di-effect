# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: status report projects Tao chain context

- GIVEN the harness surface map contains a `tao_chain`
- WHEN the read-only harness status report is built
- THEN the JSON report MUST include the Tao chain from the source map
- AND the JSON report schema version MUST be `5`
- AND the human-readable status report MUST render the Tao chain
- AND the rendering MUST remain derived from the report payload without mutating runtime state
