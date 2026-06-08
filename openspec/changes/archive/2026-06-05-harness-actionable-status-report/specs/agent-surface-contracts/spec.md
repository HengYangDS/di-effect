# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: human status report renders actionable harness posture

- GIVEN the read-only harness status report contains external mechanism coverage rows, review
  triggers, and feedback-loop rows
- WHEN `di-effect repo check governance agent-harness-status` renders the human-readable report
- THEN the human-readable report MUST include external mechanism coverage rows with their external
  reference ids and repo projection refs
- AND it MUST include review trigger required actions
- AND it MUST include feedback-loop failure and implementation signals
- AND the rendering MUST remain derived from the report payload without changing JSON schema version
