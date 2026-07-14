# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Handoff And Capsule Carriers Stay Bounded

Control-plane handoff, board, awareness, status JSON, and capsule carriers MUST remain bounded
previews with artifact references for deep recovery. Agent-facing continuation tooling MUST also
expose archived extraction evidence state as bounded, read-only evidence that can be mined without
merging the retained worktree. Task convergence profiles and status task payloads MUST expose typed
completion claims as bounded projections over existing closeout, public-ref, and remote-CI proof
evidence rather than as a new lifecycle authority.

#### Scenario: publication completion becomes ready only with public ref and CI proof

- GIVEN a task convergence profile or status JSON task payload includes a closeout-ready task
- AND the task branch exists in the local Git graph
- AND the task branch is an ancestor of current local `origin/dev` and `origin/master`
- AND retained remote CI evidence contains successful observations for those current public ref SHAs
- WHEN completion claims are projected
- THEN `completion_claims.publication_complete.ready` MUST be true
- AND the publication claim MUST include proof references for the public refs and retained remote CI
  evidence

#### Scenario: unpublished task branch blocks publication completion

- GIVEN a task convergence profile or status JSON task payload includes a locally complete task
- AND retained remote CI evidence contains successful public ref observations
- BUT the task branch is not contained by current local `origin/dev` or `origin/master`
- WHEN completion claims are projected
- THEN `completion_claims.publication_complete.ready` MUST be false
- AND the publication claim MUST report public-ref containment gaps
