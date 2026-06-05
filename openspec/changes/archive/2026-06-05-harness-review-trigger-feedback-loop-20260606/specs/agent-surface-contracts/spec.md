# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Maintenance Posture Stays Machine-Readable

Agent-facing harness maintenance posture MUST keep unresolved design questions, deferred design
questions, and review triggers machine-readable instead of leaving future harness work as prose-only
notes.

#### Scenario: harness review triggers bind to feedback loops

- GIVEN `docs/_meta/agent_harness_surface_map.json` carries review trigger rows
- WHEN `di-effect repo check governance agent-harness` validates maintenance posture
- THEN each review trigger row MUST carry non-empty `feedback_loop_refs`
- AND each review trigger feedback-loop ref MUST reference a declared `feedback_loops` row
- AND feedback-loop refs MUST NOT create a second lifecycle authority beside OpenSpec or Tao

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: status report projects review trigger feedback-loop refs

- GIVEN the harness surface map includes valid review triggers
- WHEN `di-effect repo check governance agent-harness-status --json` builds the report
- THEN the JSON report MUST project review trigger feedback-loop refs
- AND the JSON report schema version MUST be `10`
- AND the human-readable status report MUST render review trigger feedback-loop refs
