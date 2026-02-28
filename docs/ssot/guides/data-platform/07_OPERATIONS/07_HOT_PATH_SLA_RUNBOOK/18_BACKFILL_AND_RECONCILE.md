# Backfill and Reconcile

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../07_HOT_PATH_SLA_RUNBOOK.md](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Recover correctness without breaking L1 SLA.

Trigger conditions:

- patch backlog exceeds threshold for N windows.
- `quality.pass=false` on hot path outputs.
- late-event volume exceeds the designed patch capacity.

Procedure (minimal):

1. Freeze patch writes for the affected window.
2. Recompute minute bars from tick/quote source for the window.
3. Write patch rows with incremented `patch_version`.
4. Validate `quality.pass` and PIT invariants.
5. Resume patch and update the data map status.

Notes:

- Keep backfill windows small and deterministic.
- Use PIT as the final authority for audit.

---
