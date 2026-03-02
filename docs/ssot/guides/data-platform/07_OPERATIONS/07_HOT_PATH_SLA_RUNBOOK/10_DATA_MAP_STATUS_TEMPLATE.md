# Data Map Status Template

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Keep the data map aligned with hot path health.

Status update payload (example):

```json
{
  "id": "ds://market/minute_rt",
  "tier": "gold",
  "status": "yellow",
  "reason": "minute publish delay > 5s for 3 windows",
  "freshness_sla_s": 5,
  "freshness_p99_s": 8,
  "quality_pass": true,
  "lineage_coverage_pct": 0.97,
  "last_refresh_ts": "2026-02-10T03:10:00Z",
  "release_version": "2026.1",
  "owner": "platform"
}
```

Update rules:

- Set `status=red` on P1 incidents or `quality.pass=false`.
- Set `status=yellow` during degradation or active backfill.
- Set `status=green` after 3 clean windows and backfill completion.

Cadence:

- Update on each P1/P2 incident, backfill completion, and daily close.
