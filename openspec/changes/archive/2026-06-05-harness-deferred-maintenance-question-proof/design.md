# Design: harness-deferred-maintenance-question-proof

---

## Context

Maintenance-question status is part of the harness operating membrane. `unresolved` means a design
question is open, `decided` means a decision has repository proof, and `deferred` should mean the
question has a bounded revisit condition. Without a trigger, deferred status weakens the queue by
reducing unresolved count without preserving decision pressure.

## Decision

- Treat `deferred` as a governed status with mandatory `revisit_trigger` and `proof_refs`.
- Keep deferred questions visible in status reports with a separate count.
- Keep unresolved count focused on questions that need current decision work.
- Defer `generated-map-source` until there is a second governed source or repeated duplicated map
  maintenance.

## Boundary

- Deferred questions do not count as decided.
- Deferred questions do not require `decision_date`.
- Deferred questions do not change residue status counts.
- This change does not generate the map or promote the status report to a tracked artifact.
