# Workload Classification and Scheduling (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Separate batch, interactive, and hot-path workloads with stable policies.

Key takeaways:

- Workload type is declared in metadata and drives scheduling.
- Hot path stays isolated from backfills and ad-hoc queries.
- Queue policy maps to `resource.queue` and concurrency caps.

| Workload       | Tag                          | Queue      | Default policy         |
| -------------- | ---------------------------- | ---------- | ---------------------- |
| Hot path       | `workload.class=hot`         | `queue.l1` | preempt + strict SLA   |
| Interactive    | `workload.class=interactive` | `queue.l2` | burstable + capped     |
| Batch/backfill | `workload.class=batch`       | `queue.l3` | best-effort + throttle |

Notes:

- Set `resource.queue` and `resource.concurrency` via policy, not inline overrides.
- Backfill runs must not consume hot path pools.
