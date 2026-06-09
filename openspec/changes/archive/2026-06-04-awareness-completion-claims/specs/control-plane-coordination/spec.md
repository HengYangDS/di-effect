# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Handoff And Capsule Carriers Stay Bounded

Control-plane handoff, board, awareness, status JSON, and capsule carriers MUST remain bounded
previews with artifact references for deep recovery. Agent-facing continuation tooling MUST also
expose archived extraction evidence state as bounded, read-only evidence that can be mined without merging
the retained worktree. Task convergence profiles, status task payloads, and awareness task reports
MUST expose typed completion claims as bounded projections over existing closeout, public-ref, and
remote-CI proof evidence rather than as a new lifecycle authority.

#### Scenario: awareness task reports expose typed completion claims

- GIVEN coordination awareness builds a task report for a task with a closeout plan
- WHEN the awareness payload is assembled
- THEN the task report MUST include `completion_claims`
- AND those claims MUST be derived from the same closeout plan and publication proof rules as status
  JSON and task convergence profiles

#### Scenario: unknown workspace cleanliness blocks publication completion

- GIVEN a locally complete task has public ref and retained remote CI proof
- BUT Git dirty-state inspection cannot prove the local worktree is clean
- WHEN completion claims are projected
- THEN `completion_claims.publication_complete.ready` MUST be false
- AND the publication claim MUST report `workspace_clean` as a blocking gap
