# Design: Remote Docs Mdformat Spec Drift

---

## Context

The hosted GitLab docs job runs in a clean Docker checkout and reported markdown-format drift in
three live OpenSpec spec files. The local pre-push full policy did run, but the markdown-format step
used a scoped cache path and did not re-evaluate those files.

## Decision

Close this batch by applying the repository-owned markdown formatter to the exact files reported by
hosted CI. This keeps the repair mechanical and avoids introducing a second markdown-format rule.

## Follow-Up Boundary

The cache behavior is a separate mechanism concern. This repair records the miss and restores the
published branch to green; a dedicated CI/cache parity task can decide whether the local pre-push
cache should force-refresh full-scope docs format after large OpenSpec archive batches.
