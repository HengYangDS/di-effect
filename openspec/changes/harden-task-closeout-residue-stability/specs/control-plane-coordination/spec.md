## MODIFIED Requirements

### Requirement: Task Closeout Audit Classifies Local Task Branches Conservatively

Local task-closeout audit MUST treat stale `prunable` Git worktree metadata as ref-only residue
instead of a live active task worktree.

#### Scenario: Audit reports a landed prunable task worktree as ref-only residue

- GIVEN local `task/example-fix` still exists as a local task ref
- AND `git worktree list --porcelain` marks the former linked task checkout as `prunable`
- AND the branch is already landed in the primary integration branch
- WHEN `python -m scripts.git.audit_task_closeout` runs
- THEN the report MUST classify that branch from ref state rather than active worktree state
- AND it MUST keep the branch eligible for canonical local-first closeout
- AND the reason codes MUST surface the stale `prunable` metadata for reviewability

### Requirement: Local-First Task Closeout And Bootstrap Flows Repair Stale Worktree Residue

Mutating task bootstrap, archive, retirement, and closeout flows MUST prune stale worktree metadata
before active-branch binding or ref deletion decisions.

#### Scenario: Closeout prunes stale worktree metadata before landed ref archival

- GIVEN local `task/example-fix` is already landed in the primary branch
- AND its former linked worktree directory is gone
- AND `git worktree list --porcelain` still reports the branch as `prunable`
- WHEN the operator runs `python -m scripts.git.closeout_task_branch task/example-fix --delete`
- THEN the runtime MUST prune stale worktree metadata before archive/delete decisions
- AND it MUST archive and delete the landed local task ref without requiring manual metadata repair

### Requirement: Dirty Task Handoff Default Branch Names Stay Stable Across Repeated Recovery

Automatic dirty-task handoff branch naming MUST collapse prior terminal handoff stamps before
appending the next default handoff suffix.

#### Scenario: Repeated handoff reuses one stable task suffix

- GIVEN the dirty source branch is already named `task/example-fix-handoff-20260401-140000`
- OR the source branch already carries multiple trailing handoff stamps from earlier recovery
- WHEN `python -m scripts.git.handoff_task_worktree task/example-fix-handoff-20260401-140000` runs without an explicit `--branch`
- THEN the generated target branch MUST keep the base `task/example-fix` identity
- AND it MUST append exactly one new `-handoff-<timestamp>` suffix
- AND it MUST NOT grow by recursively preserving earlier terminal handoff stamps in the new name
