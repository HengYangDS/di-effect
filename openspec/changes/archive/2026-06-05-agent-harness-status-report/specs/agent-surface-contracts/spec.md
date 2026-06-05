# agent-surface-contracts Delta

## ADDED Requirements

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, or hide open residue.

#### Scenario: status report renders current residue state

- GIVEN `docs/_meta/agent_harness_surface_map.json` declares residue status rows
- WHEN `di-effect repo check governance agent-harness-status` runs
- THEN the command MUST emit a bounded human-readable status report
- AND it MUST include surface counts, residue counts, validation state, and open residue next
  actions
- AND open residue MUST NOT make the command fail when the source map is valid

#### Scenario: status report emits machine JSON

- GIVEN `docs/_meta/agent_harness_surface_map.json` declares residue status rows
- WHEN `di-effect repo check governance agent-harness-status --json` runs
- THEN the command MUST emit one JSON document with source map ref, authority refs, summary, surface
  family projections, residue status rows, open residue rows, and validation issues
- AND the JSON report status MUST be `open_residue` when the source map is valid and at least one
  residue row remains open

#### Scenario: invalid source map blocks status projection

- GIVEN the harness surface map is missing or invalid
- WHEN the status report command runs
- THEN the command MUST report validation issues
- AND it MUST return non-zero because the status projection cannot be trusted
