# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: status report projects surface family boundaries

- GIVEN the harness surface map contains surface family rows with role, gap, and `must_not_own`
  boundaries
- WHEN the read-only harness status report is built
- THEN each JSON `surface_families` row MUST include `role`, `gap`, and `must_not_own`
- AND the JSON report schema version MUST be `4`
- AND the human-readable status report MUST include surface boundary rows with the surface role and
  negative authority boundary
- AND the rendering MUST remain derived from the report payload without mutating runtime state
