# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Handoff And Capsule Carriers Stay Bounded

Control-plane handoff, board, awareness, and capsule carriers MUST remain bounded previews with
artifact references for deep recovery. Agent-facing continuation tooling MUST also expose retained
extraction corpus state as bounded, read-only evidence that can be mined without merging the
retained worktree. Task convergence profiles MUST expose typed completion claims as bounded
projections over existing closeout and proof evidence rather than as a new lifecycle authority.

#### Scenario: task convergence distinguishes local completion from publication completion

- GIVEN a task convergence profile is derived from a handoff-ready task
- AND the task closeout plan is closeout-ready
- WHEN an agent or status consumer inspects the convergence profile
- THEN `completion_claims.local_task_complete.ready` MUST be true
- AND the local task completion claim MUST include supporting proof references from the existing
  closeout plan when present
- AND `completion_claims.publication_complete.ready` MUST remain false until explicit publication
  proof is available
- AND the local task completion claim MUST report `publication_complete` as a stronger unsatisfied
  claim

#### Scenario: missing closeout contract fields block local completion

- GIVEN a task convergence profile is derived from a handoff-ready task
- AND the existing closeout plan reports missing closeout contract fields
- WHEN an agent or status consumer inspects the convergence profile
- THEN `completion_claims.local_task_complete.ready` MUST be false
- AND its blocking gaps MUST include the missing closeout contract fields
- AND the claim MUST NOT imply that the task is locally complete
