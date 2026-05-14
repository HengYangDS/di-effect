# Delta for control-plane-coordination

---

## ADDED Requirements

### Requirement: Locked Task Worktrees Are Retained During Closeout

Task-closeout tooling MUST treat a locked linked `task/*` worktree as explicit local retention
state and MUST NOT retire that worktree or delete its branch while the lock remains.

#### Scenario: audit classifies landed locked task worktree as retained

- GIVEN a linked `task/example` worktree is locked with Git worktree metadata
- AND the branch patch is already landed in the primary integration branch
- WHEN task-closeout audit classifies local task branches
- THEN the audit entry MUST be classified as `retained_worktree`
- AND the audit entry MUST expose `worktree_locked=true`
- AND the audit entry MUST expose the lock reason when one exists
- AND the audit entry MUST NOT recommend a closeout or retirement command

#### Scenario: explicit closeout rejects retained worktree retirement

- GIVEN a linked `task/example` worktree is locked
- WHEN an operator invokes task-branch closeout for `task/example`
- THEN the command MUST fail before removing the worktree
- AND it MUST preserve the local task branch
- AND the failure MUST tell the operator to unlock the worktree before retirement

#### Scenario: landed-task retirement rejects locked worktree

- GIVEN a linked `task/example` worktree is locked
- AND the branch patch is already landed in the primary integration branch
- WHEN landed-task retirement targets `task/example`
- THEN the command MUST fail before removing the worktree
- AND it MUST preserve the local task branch
- AND the failure MUST tell the operator to unlock the worktree before retirement
