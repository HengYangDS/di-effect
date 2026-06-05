# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.

#### Scenario: status report fixtures include external reference observation dates

- GIVEN a status report test fixture writes a harness surface map with open residue
- AND harness map validation requires external reference rows to declare an `observed_date`
- WHEN the fixture builds a status report projection
- THEN each external reference row in the fixture MUST declare an ISO `YYYY-MM-DD` observation date
- AND the report status MUST remain `open_residue` instead of `invalid`
