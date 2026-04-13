# Delta for control-plane-coordination

______________________________________________________________________

## ADDED Requirements

### Requirement: Task Closeout Audit Classifies Local Task Closure Backlog

The repository MUST provide one explicit local-first task-closeout audit surface that classifies
active `task/*` worktrees and local task refs by closeout state and recommends the canonical next
step.

#### Scenario: audit marks landed clean task worktree as ready to retire

- GIVEN `task/example-fix` is checked out in an active linked worktree
- AND that worktree is clean
- AND local `dev` already contains every remaining task patch
- WHEN `python -m scripts.git.audit_task_closeout` runs
- THEN the report MUST classify that branch as ready for worktree retirement
- AND it MUST recommend the canonical closeout command for that task branch

#### Scenario: audit marks landed ref-only task branch as ready to archive

- GIVEN local `task/example-fix` exists as a task ref without an active linked worktree
- AND local `dev` already contains every remaining task patch
- WHEN `python -m scripts.git.audit_task_closeout` runs
- THEN the report MUST classify that branch as ready for ref-only archival
- AND it MUST recommend the canonical closeout command for that task branch

#### Scenario: audit keeps dirty task worktree in review

- GIVEN `task/example-fix` is checked out in an active linked worktree
- AND that worktree is dirty
- WHEN `python -m scripts.git.audit_task_closeout` runs
- THEN the report MUST classify that branch as review-required
- AND it MUST NOT classify that branch as closeout-ready

______________________________________________________________________

## ADDED Requirements

### Requirement: Explicit Task Closeout Reuses Local Integration And Cleanup Helpers

The repository MUST provide one explicit local-first task-closeout command that composes task
integration with guarded worktree retirement or ref-only archival, while keeping remote writes
disabled by default.

#### Scenario: closeout integrates and retires one clean linked task worktree

- GIVEN `task/example-fix` is checked out in an active linked worktree
- AND that worktree is clean
- AND the task branch still carries unlanded patch content
- WHEN the operator runs `python -m scripts.git.closeout_task_branch task/example-fix --delete`
- THEN the runtime MUST replay only pending task commits through the dedicated local integration
  worktree
- AND it MUST fast-forward local `dev`
- AND it MUST retire the linked task worktree after landing succeeds
- AND it MUST archive and delete the local task ref only after bundle verification succeeds

#### Scenario: closeout archives landed ref-only task branch without requiring a worktree

- GIVEN local `task/example-fix` exists as a task ref without an active linked worktree
- AND local `dev` already contains every remaining task patch
- WHEN the operator runs `python -m scripts.git.closeout_task_branch task/example-fix --delete`
- THEN the runtime MUST skip worktree retirement
- AND it MUST archive and delete the local task ref only after bundle verification succeeds

#### Scenario: closeout fails closed for dirty target worktree

- GIVEN `task/example-fix` is checked out in an active linked worktree
- AND that worktree is dirty
- WHEN the operator runs `python -m scripts.git.closeout_task_branch task/example-fix`
- THEN the command MUST fail before cleanup begins
- AND it MUST direct the operator to clean or preserve that worktree explicitly
