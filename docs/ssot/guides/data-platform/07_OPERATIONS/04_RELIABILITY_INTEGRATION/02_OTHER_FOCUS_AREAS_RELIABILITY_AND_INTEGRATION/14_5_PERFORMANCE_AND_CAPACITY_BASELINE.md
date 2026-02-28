# 5. Performance and Capacity Baseline

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Define minimal performance gates for production.

| Metric      | Baseline window | Target    | Action                      |
| ----------- | --------------- | --------- | --------------------------- |
| Throughput  | 7 days          | stable    | scale workers               |
| P95 latency | 7 days          | \<= SLA   | optimize                    |
| CPU usage   | 24 hours        | \<= 80%   | adjust `resource.cpu`       |
| Memory      | 24 hours        | \<= 80%   | adjust `resource.memory_mb` |
| Queue wait  | 24 hours        | \<= 5 min | rebalance `resource.queue`  |

Notes:

- Use p95 for latency and throughput.
- Collect baselines per `catalog.tier`.

Trigger actions (when breached):

| Condition          | Action                     | Owner    | Notes                   |
| ------------------ | -------------------------- | -------- | ----------------------- |
| P95 latency > SLA  | increase `resource.cpu`    | ops      | scale out               |
| Queue wait > 5 min | rebalance queues           | platform | adjust `resource.queue` |
| Memory > 80%       | raise `resource.memory_mb` | ops      | avoid OOM               |
| Throughput drop    | investigate                | owner    | check partitions        |
