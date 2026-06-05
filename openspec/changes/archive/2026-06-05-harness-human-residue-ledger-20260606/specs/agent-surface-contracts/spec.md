# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: human status report renders the full residue ledger

- GIVEN the read-only harness status report contains residue status rows
- WHEN `di-effect repo check governance agent-harness-status` renders the human-readable report
- THEN the human-readable report MUST include every residue row id, status, owner surface, summary,
  and source finding ids from the report payload
- AND it MUST expose optional proof refs, next action, or rationale when present
- AND the rendering MUST remain derived from the report payload without changing JSON schema version
- AND the human report MUST NOT hide accepted or closed residue rows when no open residue remains
