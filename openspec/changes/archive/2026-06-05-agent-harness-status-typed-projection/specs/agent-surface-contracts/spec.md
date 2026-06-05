# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: residue projections keep optional fields type-safe

- GIVEN a residue status row includes optional proof refs, next action, or rationale fields
- WHEN the status report builds the residue projection
- THEN the projection helper MUST preserve the `dict[str, object]` return contract
- AND the emitted keys and values MUST remain unchanged for JSON and human report consumers
