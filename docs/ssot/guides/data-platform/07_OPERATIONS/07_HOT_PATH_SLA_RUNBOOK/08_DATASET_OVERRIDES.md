# Dataset Overrides

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Allow per-dataset SLO adjustments without breaking policy.

Override rules:

- Use `catalog.tier` as the default and override only with approval.
- Overrides must be time-bounded (expiry date) and recorded in audit events.
- Do not lower SLOs for gold datasets without a published remediation plan.

Required metadata for overrides:

- `dataset.id`, `catalog.tier`, `ownership.team`
- `obs.freshness_sla_s` (new target)
- `sla.max_duration_s` (runtime cap)
- `release.version` (scope of change)

Override example (temporary relax):

```yaml
metadata:
  dataset.id: ds://market/minute_rt
  catalog.tier: gold
  obs.freshness_sla_s: 10
  sla.max_duration_s: 600
  ownership.team: platform
  release.version: 2026.1
```

Audit expectations:

- Emit `audit.slo_override_requested` and `audit.slo_override_approved`.
- Record expiry date and rollback plan in the audit payload.
- Revert to tier defaults after the expiry window.
