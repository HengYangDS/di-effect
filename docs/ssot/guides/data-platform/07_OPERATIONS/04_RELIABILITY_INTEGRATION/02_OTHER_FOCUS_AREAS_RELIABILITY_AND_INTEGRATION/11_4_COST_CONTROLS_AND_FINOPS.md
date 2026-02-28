# 4. Cost Controls and FinOps

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Make cost visible and controllable.

| Tag              | Source   | Use             |
| ---------------- | -------- | --------------- |
| `ownership.team` | metadata | cost allocation |
| `catalog.tier`   | metadata | storage class   |
| `resource.queue` | metadata | pool budgeting  |

Guardrails:

- Cap `resource.concurrency` by tier.
- Enforce budget alerts on high-tier pipelines.
- Require `ownership.team` and `catalog.tier` for attribution.
- Block untagged pipelines in prod.

Cost model (minimal):

| Cost driver   | Meter                                              | Attribution      | Control            |
| ------------- | -------------------------------------------------- | ---------------- | ------------------ |
| Compute       | `resource.cpu`/`resource.memory_mb`/`resource.gpu` | `ownership.team` | queue caps         |
| Storage       | `catalog.tier`, `lifecycle.retention_days`         | `catalog.owner`  | retention/archival |
| Network       | cross-region `source.uri`/`sink.uri`               | platform         | locality policy    |
| Orchestration | run count + retries                                | platform         | retry caps         |

Budget enforcement tiers:

| Tier     | Trigger       | Action             | Notes    |
| -------- | ------------- | ------------------ | -------- |
| Warn     | >= 80% budget | notify owner       | no block |
| Throttle | >= 100%       | cap concurrency    | auto     |
| Freeze   | >= 120%       | block non-critical | approval |

Optimization levers:

- Partition sizing and compaction cadence.
- Compression and column pruning.
- Cache hot joins for repeatable windows.
- Reduce retries after deterministic failures.
