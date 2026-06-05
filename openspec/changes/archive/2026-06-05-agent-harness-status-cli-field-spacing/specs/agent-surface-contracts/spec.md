# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.

#### Scenario: status CLI tests ignore report label padding

- GIVEN the agent harness status command renders a human-facing invalid report
- WHEN a test verifies the rendered status field
- THEN the assertion MUST verify the `Status` field and `invalid` value
- AND it MUST NOT bind the exact amount of structured report label padding
