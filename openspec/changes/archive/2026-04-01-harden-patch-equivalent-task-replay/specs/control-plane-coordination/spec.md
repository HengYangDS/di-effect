# Spec

______________________________________________________________________

## MODIFIED Requirements

### Requirement: Primary Checkout Remains Canonical Integration Root

The repository primary checkout MUST stay on the canonical integration branch, MUST treat
`integration/dev` as a local proof lane, and MUST separate remote candidate publication from
accepted integration history.

#### Scenario: repeated local integration replays only pending task commits

- GIVEN a finished `task/example-fix` branch was already replayed into local `dev` through the
  dedicated integration worktree
- AND the task branch later receives one additional linear follow-up commit such as OpenSpec
  closeout
- WHEN the operator runs the tracked local integration command again for that same task branch
- THEN the runtime MUST skip task commits whose patches are already present in the target
  integration branch
- AND it MUST replay only commits that still carry unlanded patch content

### Requirement: Guarded Task Worktree Retirement Preserves Local Recovery

The repository MUST provide one explicit local-first task-worktree retirement surface that removes
only clean landed linked task worktrees and archives the backing local `task/*` ref before
optional local ref deletion.

#### Scenario: retirement accepts patch-equivalent landed task branches

- GIVEN `task/example-fix` is checked out in an active linked worktree
- AND local `dev` already contains patch-equivalent copies of every remaining task branch commit
- WHEN the operator runs `python -m scripts.git.retire_task_worktree task/example-fix`
- THEN the runtime MUST treat the task branch as landed for cleanup
- AND it MUST allow worktree retirement and local ref archive cleanup to proceed
