# Design: Audit worktree residue

## Context

The repository already enforces the core multi-worktree invariant: tracked changes happen in linked
`task/*` worktrees while the primary checkout stays on `dev`. The remaining operational gap sits one
step earlier than deletion itself. Repo-named sibling directories and temp leftovers accumulate over
time, but the operator has to rediscover the safety boundary every time:

- registered worktrees must stay protected;
- unregistered git checkouts are dangerous enough that they need human review; and
- temp leftovers can be auto-classified only when they are obviously low risk.

This change makes that boundary executable through one read-only audit surface.

______________________________________________________________________

## Decisions

1. Keep the audit read-only.
   The command reports `protected`, `review`, and `safe_to_delete` candidates, but it does not
   delete anything itself.
1. Use `git worktree list --porcelain` as the protection source of truth.
   Registered worktree paths are canonical; anything outside that set is not treated as a protected
   checkout automatically.
1. Never auto-classify unregistered git checkouts as safe.
   A repo-named sibling directory with `.git` stays `review` even if it looks stale, because it may
   still contain branch-local work or external remotes.
1. Limit automatic safe-delete classification to low-risk temp residue.
   Empty temp directories are safe immediately. Non-empty temp directories become `safe_to_delete`
   only when they are stale and no running process command line references them.
1. Keep the scope focused.
   The first version audits repo-named sibling directories, top-level temp residue, and the known
   GitHub Copilot cache nests under the temp root. It deliberately avoids broader IDE cache trees
   because those paths are noisy and frequently active under multi-agent use.

______________________________________________________________________

## Validation

- Add focused unit tests for worktree parsing and candidate classification.
- Sync the CLI inventory so the runbook registry exposes the new command.
- Run `openspec validate --changes` after the delta spec and tasks are in place.
