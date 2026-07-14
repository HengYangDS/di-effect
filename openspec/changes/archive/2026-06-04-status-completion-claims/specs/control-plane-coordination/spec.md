# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Handoff And Capsule Carriers Stay Bounded

Control-plane handoff, board, awareness, status JSON, and capsule carriers MUST remain bounded
previews with artifact references for deep recovery. Agent-facing continuation tooling MUST also
expose archived extraction evidence state as bounded, read-only evidence that can be mined without
merging the retained worktree. Task convergence profiles and status task payloads MUST expose typed
completion claims as bounded projections over existing closeout and proof evidence rather than as a
new lifecycle authority.

#### Scenario: status JSON exposes typed completion claims

- GIVEN `di-effect control-plane status --json` renders a task with a closeout plan
- WHEN the task payload is emitted
- THEN the task payload MUST include `completion_claims`
- AND `completion_claims.local_task_complete` MUST be derived from the same closeout plan readiness
  as the task convergence profile
- AND `completion_claims.publication_complete` MUST remain false until explicit publication proof is
  available
