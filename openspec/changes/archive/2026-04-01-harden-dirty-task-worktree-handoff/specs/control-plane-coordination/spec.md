# Delta for control-plane-coordination

______________________________________________________________________

## ADDED Requirements

### Requirement: Dirty Task Worktrees Can Hand Off Local Scope Before Retirement

The repository MUST provide one explicit local-first handoff path that preserves dirty task-worktree
scope in a fresh task worktree before the landed source worktree is retired.

#### Scenario: handoff preserves dirty task-worktree scope into a new task worktree

- GIVEN `task/example-fix` is checked out in an active dirty task worktree
- AND the operator runs `python -m scripts.git.handoff_task_worktree task/example-fix`
- WHEN the handoff completes successfully
- THEN the runtime MUST copy tracked and untracked dirty scope into a clean target task worktree
- AND it MUST leave the source task worktree intact unless explicit source cleanup was requested

#### Scenario: handoff can retire a landed dirty source task worktree after transfer

- GIVEN `task/example-fix` is checked out in an active dirty task worktree
- AND local `dev` already contains every remaining source-branch patch
- AND the operator runs `python -m scripts.git.handoff_task_worktree task/example-fix --drop-source --retire-source --delete`
- WHEN the handoff completes successfully
- THEN the runtime MUST clear the transferred dirty scope from the source worktree
- AND it MUST retire the source task worktree and archive/delete the landed source ref

#### Scenario: handoff refuses source retirement for unlanded task branch

- GIVEN `task/example-fix` is checked out in an active dirty task worktree
- AND the source branch is not yet landed in local `dev`
- WHEN the operator runs `python -m scripts.git.handoff_task_worktree task/example-fix --drop-source --retire-source`
- THEN the runtime MUST fail before source cleanup begins
- AND it MUST explain that retirement requires a landed source branch
