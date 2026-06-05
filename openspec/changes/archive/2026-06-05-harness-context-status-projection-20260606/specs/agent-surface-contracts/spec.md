# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: status report projects harness context proof rows

- GIVEN the harness surface map contains conversation constraints, completeness tests, and coverage
  findings
- WHEN the read-only harness status report is built
- THEN the JSON report MUST include `conversation_constraints`, `completeness_tests`, and
  `coverage_findings` rows
- AND the JSON report summary MUST include conversation constraint, completeness test, and coverage
  finding counts
- AND the JSON report schema version MUST be `3`
- AND the human-readable status report MUST include the context, completeness, and coverage rows
- AND the rendering MUST remain derived from the report payload without mutating runtime state
