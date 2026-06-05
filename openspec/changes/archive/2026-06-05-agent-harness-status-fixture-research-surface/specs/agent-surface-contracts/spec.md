# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.

#### Scenario: status report fixtures include research surface authority

- GIVEN a status report test fixture writes a harness surface map with open residue
- AND harness map validation requires the research surface declared by the map authority
- WHEN the fixture builds a status report projection
- THEN the fixture MUST include `docs/studies/README.md`
- AND the report status MUST remain `open_residue` instead of `invalid`
