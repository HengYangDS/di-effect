# Escalation Playbook

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Standardize response for hot path incidents.

P1 (SLA breach, publish errors):

1. Page ops + platform; declare incident.
1. Apply degradation ladder step 1-2 immediately.
1. Trigger failover if source or storage errors persist.
1. Notify trading + risk stakeholders within 15 minutes.

P2 (lag or backlog growth):

1. Open ticket; assign platform + data engineering.
1. Tune watermarks, scale consumers, or batch patch writes.
1. Schedule backfill if backlog persists beyond 60 minutes.

P3 (non-critical drift):

1. Notify owner; track in weekly report.
1. Document root cause and prevention steps.

Closure criteria:

- `hot.e2e_latency_ms` p99 back within tier target.
- `hot.publish_error_rate` below threshold.
- Patch backlog cleared or backfill scheduled with evidence.
