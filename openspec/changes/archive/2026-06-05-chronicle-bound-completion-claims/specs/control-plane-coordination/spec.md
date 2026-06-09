# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Handoff And Capsule Carriers Stay Bounded

Control-plane handoff, board, awareness, status JSON, and capsule carriers MUST remain bounded
previews with artifact references for deep recovery. Agent-facing continuation tooling MUST also
expose archived extraction evidence state as bounded, read-only evidence that can be mined without merging
the retained worktree. Task convergence profiles, status task payloads, and awareness task reports
MUST expose typed completion claims as bounded projections over existing closeout, Chronicle,
public-ref, and remote-CI proof evidence rather than as a new lifecycle authority.

#### Scenario: task convergence distinguishes local completion from publication completion

- GIVEN a task convergence profile is derived from a handoff-ready task
- AND the task closeout plan is closeout-ready
- AND matching Chronicle evidence exists for the task id or task branch
- WHEN an agent or status consumer inspects the convergence profile
- THEN `completion_claims.local_task_complete.ready` MUST be true
- AND the local task completion claim MUST include supporting proof references from the existing
  closeout plan when present
- AND the local task completion claim MUST include bounded Chronicle evidence refs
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

#### Scenario: missing Chronicle evidence blocks local completion

- GIVEN a task convergence profile is derived from a handoff-ready task
- AND the task closeout plan is closeout-ready
- BUT no matching Chronicle evidence exists for the task id or task branch
- WHEN completion claims are projected
- THEN `completion_claims.local_task_complete.ready` MUST be false
- AND its blocking gaps MUST include `chronicle_evidence`
- AND the claim MUST NOT treat closeout-plan prose alone as judged execution truth

#### Scenario: status JSON exposes typed completion claims

- GIVEN `di-effect control-plane status --json` renders a task with a closeout plan
- WHEN the task payload is emitted
- THEN the task payload MUST include `completion_claims`
- AND `completion_claims.local_task_complete` MUST be derived from the same closeout and Chronicle
  evidence rules as the task convergence profile
- AND `completion_claims.publication_complete` MUST remain false until explicit publication proof is
  available

#### Scenario: publication completion becomes ready only with public ref, CI, and Chronicle proof

- GIVEN a task convergence profile or status JSON task payload includes a closeout-ready task
- AND the task branch exists in the local Git graph
- AND the task branch is an ancestor of current local `origin/dev` and `origin/master`
- AND retained remote CI evidence contains successful observations for those current public ref SHAs
- AND matching Chronicle evidence exists for the task id or task branch
- WHEN completion claims are projected
- THEN `completion_claims.publication_complete.ready` MUST be true
- AND the publication claim MUST include proof references for the public refs and retained remote CI
  evidence
- AND the publication claim MUST include bounded Chronicle evidence refs

#### Scenario: unpublished task branch blocks publication completion

- GIVEN a task convergence profile or status JSON task payload includes a locally complete task
- AND retained remote CI evidence contains successful public ref observations
- BUT the task branch is not contained by current local `origin/dev` or `origin/master`
- WHEN completion claims are projected
- THEN `completion_claims.publication_complete.ready` MUST be false
- AND the publication claim MUST report public-ref containment gaps

#### Scenario: awareness task reports expose typed completion claims

- GIVEN coordination awareness builds a task report for a task with a closeout plan
- WHEN the awareness payload is assembled
- THEN the task report MUST include `completion_claims`
- AND those claims MUST be derived from the same closeout, Chronicle, and publication proof rules as
  status JSON and task convergence profiles

#### Scenario: unknown workspace cleanliness blocks publication completion

- GIVEN a locally complete task has public ref, retained remote CI proof, and Chronicle evidence
- BUT Git dirty-state inspection cannot prove the local worktree is clean
- WHEN completion claims are projected
- THEN `completion_claims.publication_complete.ready` MUST be false
- AND the publication claim MUST report `workspace_clean` as a blocking gap
