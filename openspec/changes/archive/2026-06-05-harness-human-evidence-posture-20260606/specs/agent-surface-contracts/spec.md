# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: human status report renders authority and maintenance posture

- GIVEN the read-only harness status report contains authority refs and maintenance question rows
- WHEN `di-effect repo check governance agent-harness-status` renders the human-readable report
- THEN the human-readable report MUST include authority refs from the report payload
- AND it MUST include maintenance question status, owner surface, decision surface, and rationale
  rows
- AND decided or deferred maintenance question rows MUST expose their optional decision date,
  revisit trigger, and proof refs when present
- AND the rendering MUST remain derived from the report payload without changing JSON schema version
