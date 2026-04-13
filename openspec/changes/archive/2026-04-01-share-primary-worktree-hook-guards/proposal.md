# Proposal: Share primary worktree hook guards

## Why

`origin/dev` already enforces the primary-worktree invariants:

- the primary checkout stays pinned to `dev`;
- tracked staged commits from the primary checkout are rejected; and
- linked `task/*` worktrees remain the implementation surface.

The remaining gap is execution drift inside the hook entrypoints themselves. `pre-commit` and
`pre-push` each launch primary-worktree guards through their own local subprocess wrapper logic.
That duplicates the guard-entry contract, makes future changes easier to miss in one hook, and adds
avoidable maintenance noise around a repo-critical invariant.

This follow-up change keeps behavior stable while consolidating the hook-entry runner into one shared
helper.

______________________________________________________________________

## What Changes

- add one shared git-hook helper that launches primary-worktree guard modules from hook entrypoints
- route `pre-commit` and `pre-push` through that helper instead of duplicating subprocess wrapper
  logic inline
- extend hook regression coverage so the shared guard runner stays enforced at both commit and push
  entrypoints

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=git hook entrypoints that enforce primary-worktree invariants MUST
  reuse one shared guard-launch runner so commit and push stages stay aligned without duplicating
  hook-local subprocess wiring; facet:lifecycle=validation,runtime; facet:surface=cli;
  facet:consumer=agent,hybrid; facet:authority=repo-local

______________________________________________________________________

## Impact

- [`.githooks/_primary_worktree_guards.py`](../../../../.githooks/_primary_worktree_guards.py)
- [`.githooks/pre-commit`](../../../../.githooks/pre-commit)
- [`.githooks/pre-push`](../../../../.githooks/pre-push)
- [`tests/unit/scripts/test_pre_commit_hook.py`](../../../../tests/unit/scripts/test_pre_commit_hook.py)
- [`tests/unit/scripts/test_pre_push_hook.py`](../../../../tests/unit/scripts/test_pre_push_hook.py)
