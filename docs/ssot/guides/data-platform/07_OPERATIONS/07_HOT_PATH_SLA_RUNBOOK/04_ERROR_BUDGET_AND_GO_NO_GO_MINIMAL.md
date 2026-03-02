# Error Budget and Go-No-Go (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Tie hot path changes to SLA compliance and prevent slow drift.

Error budget (example, monthly):

- Window: 1 minute.
- Target: 99.9% of windows meet `hot.e2e_latency_ms` p99 \<= 5000 and `hot.publish_error_rate` \<=
  1%.
- Budget: `total_windows * 0.1%` (20 trading days * 390 minutes = 7800 windows -> 7-8 windows).
- Track by dataset when possible; roll up by `catalog.tier`.

Budget burn actions (minimal):

| Condition                          | Action                                                      |
| ---------------------------------- | ----------------------------------------------------------- |
| > 50% budget burn before mid-month | freeze non-critical changes; require approval for overrides |
| > 80% budget burn                  | no-go for new releases; prefer degradation ladder           |
| >= 100% budget burn                | declare incident; reduce scope until stable                 |

Go/No-Go checklist (major change or new dataset):

| Gate              | Threshold                                       | Evidence                               |
| ----------------- | ----------------------------------------------- | -------------------------------------- |
| L1 P99 coverage   | \<= 5s for >= 95% trading windows (last 5 days) | hot path dashboard                     |
| Patch backlog     | \<= tier threshold for >= 95% windows           | patch backlog panel                    |
| PIT reconcile     | diff \<= 0.5% for last backfill window          | PIT report                             |
| Failover drill    | RTO \<= 60s, no data gap                        | drill record (see reliability runbook) |
| Runbook readiness | on-call + rollback plan approved                | audit event                            |

Notes:

- Use `catalog.tier` to tighten thresholds for gold datasets.
- If any P1 incident is active, default to no-go.
