# Delta for control-plane-coordination

---

## MODIFIED Requirements

### Requirement: Task Worktree Bootstrap Preserves Primary IDE Separation

Task-worktree bootstrap MUST prune stale `prunable` worktree metadata before deciding whether a
canonical task worktree already exists or whether the target path is still reserved.

#### Scenario: bootstrap prunes stale worktree residue before reusing a task branch

- GIVEN a prior linked `task/example-fix` worktree directory is already gone
- AND `git worktree list --porcelain` still reports that branch as `prunable`
- WHEN another bootstrap request targets `task/example-fix`
- THEN the runtime MUST prune stale worktree metadata before active-branch binding checks
- AND it MUST allow canonical task-worktree reuse or recreation without manual Git metadata repair

### Requirement: Task Closeout Audit Classifies Local Task Closure Backlog

Task-closeout audit MUST treat stale `prunable` Git worktree metadata as ref-only residue instead
of a live active task worktree.

#### Scenario: audit reports a landed prunable task worktree as ref-only residue

- GIVEN local `task/example-fix` still exists as a local task ref
- AND `git worktree list --porcelain` marks the former linked task checkout as `prunable`
- AND local `dev` already contains every remaining task patch
- WHEN `python -m scripts.git.audit_task_closeout` runs
- THEN the report MUST classify that branch from ref state rather than active worktree state
- AND it MUST keep the branch eligible for canonical local-first closeout
- AND the reason codes MUST surface the stale `prunable` metadata for reviewability

### Requirement: Explicit Task Closeout Reuses Local Integration And Cleanup Helpers

Mutating local-first task closeout MUST prune stale worktree metadata before deciding whether a
landed task branch still has an active worktree binding.

#### Scenario: closeout prunes stale worktree metadata before landed ref archival

- GIVEN local `task/example-fix` is already landed in `dev`
- AND its former linked worktree directory is gone
- AND `git worktree list --porcelain` still reports the branch as `prunable`
- WHEN the operator runs `python -m scripts.git.closeout_task_branch task/example-fix --delete`
- THEN the runtime MUST prune stale worktree metadata before archive/delete decisions
- AND it MUST archive and delete the landed local task ref without requiring manual metadata repair

### Requirement: Dirty Task Worktrees Can Hand Off Local Scope Before Retirement

Default dirty-task handoff branch naming MUST collapse prior terminal handoff stamps before
appending the next generated `-handoff-<timestamp>` suffix.

#### Scenario: repeated handoff reuses one stable task suffix

- GIVEN the dirty source branch is already named `task/example-fix-handoff-20260401-140000`
- OR the source branch already carries multiple trailing handoff stamps from earlier recovery
- WHEN `python -m scripts.git.handoff_task_worktree task/example-fix-handoff-20260401-140000` runs without an explicit `--branch`
- THEN the generated target branch MUST keep the base `task/example-fix` identity
- AND it MUST append exactly one new `-handoff-<timestamp>` suffix
- AND it MUST NOT grow by recursively preserving earlier terminal handoff stamps in the new name
