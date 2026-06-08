# agent-surface-contracts Delta

## MODIFIED Requirements

### Requirement: Agent Harness Surface Maps Stay Bounded To Tao Layers

Harness surface maps MUST classify repository agent-harness surfaces by Tao layer, authority axis,
canonical paths, negative ownership boundaries, external reference posture, conversation coverage,
review triggers, feedback loops, and claim-bound residue status. They MUST NOT promote external
workflow vocabulary into agent activation authority, collapse neighboring surfaces into one
mechanism, or treat host-specific wrapper roots as canonical repository truth.

#### Scenario: doctor validates context proof refs

- GIVEN the harness map declares completeness tests and coverage findings
- WHEN `di-effect repo check governance agent-harness` validates the map
- THEN every completeness-test row MUST carry non-empty repository-local `proof_refs`
- AND every coverage-finding row MUST carry non-empty repository-local `proof_refs`
- AND those refs MUST obey the same repository artifact and Markdown-anchor validation used by other
  harness proof refs

### Requirement: Agent Harness Status Reports Stay Derived

Agent-facing harness status reports MUST be read-only projections over the machine-readable harness
surface map and repository path facts. They MUST NOT create a new harness authority, mutate runtime
state, hide open residue, or let incomplete valid-map fixtures exercise the invalid-map path.
Residue row projection helpers MUST keep optional-field mapping types explicit while preserving the
emitted payload shape.

#### Scenario: status report projects context proof refs

- GIVEN the harness surface map contains completeness-test and coverage-finding proof refs
- WHEN the read-only harness status report is built
- THEN the JSON report MUST include those proof refs on completeness-test and coverage-finding rows
- AND the JSON report schema version MUST be `7`
- AND the human-readable status report MUST render those proof refs with the context rows
- AND the rendering MUST remain derived from the report payload without mutating runtime state
