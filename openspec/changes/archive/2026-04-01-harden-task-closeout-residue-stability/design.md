# Design: Harden Task Closeout Residue Stability

______________________________________________________________________

## Summary

The hardening keeps the existing local-first workflow intact and narrows two unstable edges:

- stale `prunable` worktree metadata must stop behaving like a live checkout;
- repeated handoff cleanup must stop compounding branch names.

______________________________________________________________________

## Decisions

### 1. Parse prunable metadata but do not hide it at the source

`list_git_worktrees()` now preserves Git's `prunable` marker on `WorktreeInfo` instead of trying to
infer liveness from filesystem paths alone. That keeps the raw Git observation available for audit
and debugging.

### 2. Treat prunable rows as inactive in task-closeout decisions

Audit, bootstrap, archive, retirement, and dirty-task lookup paths now ignore prunable worktree
rows when deciding whether a branch is actively checked out. This changes behavior only for stale
metadata and preserves the fail-closed behavior for real dirty or clean linked worktrees.

### 3. Prune stale metadata only in mutating flows

Read-only audit stays read-only. Mutating workflows such as task bootstrap, closeout, archive, and
retirement now run a best-effort `git worktree prune` first. That keeps reports observational while
ensuring the actual mutation surfaces do not fail on already-deleted worktree residue.

The prune helper intentionally no-ops for synthetic non-repo test roots and only suppresses the
specific `not a git repository` error. Real Git failures still surface.

### 4. Collapse terminal handoff stamps instead of forbidding repeated handoff

Repeated handoff is still allowed because it can be the least risky local-first recovery path.
Instead of rejecting the flow, the default target branch generator strips any trailing
`-handoff-YYYYMMDD-HHMMSS` chain from the source suffix before appending the next stamp. That
preserves task identity while preventing unbounded branch-name growth.

______________________________________________________________________

## Validation

- Targeted repo-tooling unit tests covering worktree parsing, closeout, archive wrappers, task and
  integration bootstrap, and dirty-task handoff naming.
- Short Windows `--basetemp` path for archive tests to avoid unrelated long-path failures.
