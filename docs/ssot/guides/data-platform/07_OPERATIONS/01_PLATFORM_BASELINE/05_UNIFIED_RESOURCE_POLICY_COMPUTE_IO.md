# Unified Resource Policy - Compute + IO

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Use one resource model across orchestrators, distributed compute, and IO.

Key takeaways:

- `resource.*` is the canonical policy surface.
- Orchestrators, compute, and IO each map from the same keys.
- Pool configuration stays in providers, not steps.

| Policy Key             | Orchestrators  | Dask/Ray          | IO Clients       |
| ---------------------- | -------------- | ----------------- | ---------------- |
| `resource.cpu`         | task resources | `num_cpus`        | worker pool size |
| `resource.gpu`         | task resources | `num_gpus`        | n/a              |
| `resource.memory_mb`   | task memory    | memory limits     | client pool size |
| `resource.concurrency` | pools/queues   | placement groups  | max inflight     |
| `resource.queue`       | work queue     | namespace/cluster | pool id          |

Notes:

- Use `resource.*` for scheduling and throttling.
- Pool configuration stays in providers.
- IO clients enforce `max_inflight`.
