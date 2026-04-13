# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Guarded Task Worktree Retirement Preserves Local Recovery

The repository MUST provide one explicit local-first task-worktree retirement surface that removes
only clean landed linked task worktrees and archives the backing local `task/*` ref before
optional local ref deletion.

#### Scenario: retirement removes one clean landed task worktree and preserves the local ref by default

- GIVEN `task/example-fix` is checked out in an active linked worktree
- AND local `dev` already contains the task branch commit ancestry
- WHEN the operator runs `python -m scripts.git.retire_task_worktree task/example-fix`
- THEN the runtime MUST remove the linked task worktree
- AND it MUST archive the local `task/example-fix` ref into an off-repo preservation batch
- AND it MUST leave the local ref intact unless `--delete` was explicitly requested

#### Scenario: dirty linked task worktree blocks retirement

- GIVEN `task/example-fix` is checked out in an active linked worktree
- AND that linked worktree is dirty
- WHEN the operator runs the task-worktree retirement command
- THEN the runtime MUST fail closed
- AND it MUST identify the dirty linked worktree path
- AND it MUST NOT remove the worktree or archive/delete the local ref

#### Scenario: unmerged task branch blocks retirement

- GIVEN `task/example-fix` is checked out in an active linked worktree
- AND local `dev` does not yet contain the task branch commit ancestry
- WHEN the operator runs the task-worktree retirement command
- THEN the runtime MUST fail closed
- AND it MUST direct the operator to integrate or export the task branch first
- AND it MUST NOT remove the worktree or archive/delete the local ref

#### Scenario: current task worktree cannot retire itself

- GIVEN the current checkout is the linked worktree for `task/example-fix`
- WHEN the operator runs the task-worktree retirement command from that same checkout
- THEN the runtime MUST fail closed
- AND it MUST direct the operator to run the cleanup from the primary checkout or another linked
  checkout
- AND it MUST NOT remove the worktree or archive/delete the local ref
