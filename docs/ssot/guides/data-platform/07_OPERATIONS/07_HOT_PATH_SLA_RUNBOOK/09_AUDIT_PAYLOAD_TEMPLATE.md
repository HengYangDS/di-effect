# Audit Payload Template

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Standardize audit events for SLO overrides and incident actions.

Example payload (override approval):

```json
{
  "event": "audit.slo_override_approved",
  "dataset_id": "ds://market/minute_rt",
  "catalog_tier": "gold",
  "requested_freshness_sla_s": 10,
  "previous_freshness_sla_s": 5,
  "reason": "temporary market data burst",
  "approver": "governance-oncall",
  "expiry": "2026-02-15T00:00:00Z",
  "rollback_plan": "restore tier defaults and backfill 1d",
  "release_version": "2026.1",
  "ownership_team": "platform"
}
```

Checklist (minimum fields):

- `event` name and timestamp
- dataset id and tier
- previous vs new SLOs
- approver + expiry
- rollback plan
- release version and ownership team
