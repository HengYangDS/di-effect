# Escalation Playbook

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../07_HOT_PATH_SLA_RUNBOOK.md](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Standardize response for hot path incidents.

P1 (SLA breach, publish errors):

1. Page ops + platform; declare incident.
2. Apply degradation ladder step 1-2 immediately.
3. Trigger failover if source or storage errors persist.
4. Notify trading + risk stakeholders within 15 minutes.

P2 (lag or backlog growth):

1. Open ticket; assign platform + data engineering.
2. Tune watermarks, scale consumers, or batch patch writes.
3. Schedule backfill if backlog persists beyond 60 minutes.

P3 (non-critical drift):

1. Notify owner; track in weekly report.
2. Document root cause and prevention steps.

Closure criteria:

- `hot.e2e_latency_ms` p99 back within tier target.
- `hot.publish_error_rate` below threshold.
- Patch backlog cleared or backfill scheduled with evidence.

---
