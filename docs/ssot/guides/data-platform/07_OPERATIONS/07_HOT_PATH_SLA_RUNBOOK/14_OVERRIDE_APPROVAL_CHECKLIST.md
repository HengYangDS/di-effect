# Override Approval Checklist

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Ensure overrides are safe, time-bound, and reversible.

Approval checklist:

- Owner request includes impact, scope, and duration.
- `dataset.id`, `catalog.tier`, and `ownership.team` are present.
- New SLOs and runtime caps are defined (`obs.freshness_sla_s`, `sla.max_duration_s`).
- Rollback plan and backfill window are specified.
- Audit events (`audit.slo_override_requested`, `audit.slo_override_approved`) recorded.
- Expiry date set and review scheduled.

Rollback gates:

- Restore tier defaults after expiry or upon P1 breach.
- Run PIT backfill for affected window if needed.
- Update data map status to green after 3 clean windows.
