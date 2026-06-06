# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Maintenance Posture Stays Machine-Readable

Agent-facing harness maintenance posture MUST keep unresolved design questions, deferred design
questions, and review triggers machine-readable instead of leaving future harness work as prose-only
notes.

#### Scenario: deferred maintenance questions bind revisit triggers

- GIVEN a maintenance question is marked `deferred`
- WHEN the agent harness map checker validates the map
- THEN the deferred row MUST carry a non-empty `revisit_trigger`
- AND the deferred row MUST carry non-empty `review_trigger_refs`
- AND each deferred review-trigger ref MUST reference a declared `review_triggers` row
- AND deferred rows MUST NOT require a decision date
- AND deferred rows MUST NOT reduce residue status counts

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: status report projects deferred maintenance-question trigger refs

- GIVEN the harness surface map includes deferred maintenance questions
- WHEN the read-only harness status report is built
- THEN deferred maintenance question rows MUST project `review_trigger_refs`
- AND the JSON report schema version MUST be `11`
- AND the human-readable status report MUST render deferred review-trigger refs
