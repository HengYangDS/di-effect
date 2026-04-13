# Design: Harden task branch archive root uniqueness

______________________________________________________________________

## Context

`archive_task_branch_refs(...)` is the shared preservation layer used by:

- direct task-ref archival
- landed task-worktree retirement
- full task-branch closeout
- dirty task-worktree handoff when it retires the landed source branch

That shared layer currently derives a default archive root from a UTC timestamp formatted only to
the second. Repeated cleanup runs inside the same second can therefore collide on the same
directory.

______________________________________________________________________

## Decision

- Keep explicit `archive_root` overrides unchanged.
- Change only the default path allocator so it finds the next unused sibling path when the base
  timestamped archive root already exists.
- Use deterministic numeric suffixes (`-01`, `-02`, ...) instead of random tokens so operators can
  still reason about archive batches chronologically.

______________________________________________________________________

## Trade-offs

- The archive root name may be slightly longer during burst cleanup periods.
- This is preferable to a false failure on a valid local cleanup command.

______________________________________________________________________

## Validation

- Unit-test two default archive runs pinned to the same timestamp and assert they allocate distinct
  archive roots.
- Re-run targeted branch-archive, closeout, and handoff-adjacent tests to confirm shared callers
  still pass.
