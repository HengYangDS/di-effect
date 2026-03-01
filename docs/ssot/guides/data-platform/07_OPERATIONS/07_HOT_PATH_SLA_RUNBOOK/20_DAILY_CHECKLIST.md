# Daily Checklist

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Keep operations predictable across trading days.

Pre-market:

- Verify ingestion health and offset movement.
- Check DolphinDB cluster capacity and write latency.
- Confirm hot path SLA dashboard is green.

Intraday:

- Watch p99 latency, watermark lag, and patch backlog.
- Apply degradation ladder when needed.
- Keep incident log updated for SLA violations.

Post-market:

- Run backfill for late-event windows.
- Validate PIT checks and data map status.
- Archive hot data per retention policy.
