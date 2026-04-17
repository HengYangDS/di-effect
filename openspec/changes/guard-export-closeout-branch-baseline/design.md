# Design: Guard export and closeout branch baseline

## Context

`export_submit_branch` and `closeout_task_branch` both assume the repository promotion path is still
in a safe baseline state before they mutate submit refs, archive task refs, or remove task
worktrees.

That assumption is too weak. If `dev`, `master`, or `integration/dev` drift apart, export and
closeout can still continue from a stale local baseline and hide promotion-path damage until later
CI or recovery steps.

---

## Decisions

1. Add one shared baseline guard for lifecycle entrypoints.
   Export and closeout should reuse the same check instead of maintaining separate branch-alignment
   logic.
1. Compare the tracked promotion baseline explicitly.
   The guard should require `dev`, `master`, and `integration/dev` to resolve to the same commit
   before lifecycle mutation continues.
1. Fail before any lifecycle side effects occur.
   If the baseline is not aligned, export must stop before submit-branch materialization and
   closeout must stop before archival or worktree deletion.
1. Return actionable failure output.
   The error should name the drifted baseline refs and tell operators to realign the primary
   promotion path first instead of attempting implicit repair.

---

## Consequences

- Export and closeout become stricter, but only at the point where drift would make the result
  unsafe.
- The repository keeps the current promotion model; this change adds validation, not automatic
  reconciliation.
- Regression coverage needs to exercise both entrypoints so later lifecycle changes cannot bypass
  the shared baseline guard.
