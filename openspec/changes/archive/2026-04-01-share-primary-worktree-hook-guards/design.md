# Design: Share primary worktree hook guards

## Context

The repo already has the substantive primary-worktree policy on `origin/dev`, but the hook
entrypoints still owned their own guard-launch plumbing. That left one avoidable maintenance risk:
branch and mutation guard behavior could stay semantically correct while the hook-entry wrapper code
silently drifted.

This change is intentionally narrower than the original mutation-guard change. It does not change
policy semantics. It only normalizes how hook entrypoints invoke existing guard modules.

______________________________________________________________________

## Decisions

1. Share only the hook-launch wrapper.
   The helper owns subprocess invocation and return-code handling only. Policy evaluation remains in
   the existing guard modules.
1. Keep pre-commit and pre-push behavior unchanged.
   `pre-commit` still runs branch guard then mutation guard. `pre-push` still runs branch guard
   only.
1. Treat this as a proof-lane execution refinement.
   The change affects local hook entrypoints and regression surfaces, not the underlying worktree
   policy contract.
1. Validate through the real fast lane.
   Because hook entrypoints sit on the local commit/push boundary, targeted tests alone are not
   sufficient. The change must also compose cleanly with `run_policy --mode fast --changed-only`.
