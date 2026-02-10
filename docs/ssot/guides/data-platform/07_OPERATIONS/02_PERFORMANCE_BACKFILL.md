# Data Platform - Operations Runbook - Performance and Backfill

- **Index**: [../README.md](../README.md)
- **Section Index**: [README.md](README.md)
- **Back**: [../../README.md](../../README.md)
- **Spec/Plan/Runner**: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-02-08
- **Reference map**: [../00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

---

## Contents

- [Performance and Robustness](#performance-and-robustness)
- [Connection Pool, Parallelism, and Resource Management](#connection-pool-parallelism-and-resource-management)
- [Backfill, Partitioning, Checkpoint, Retry](#backfill-partitioning-checkpoint-retry)

## Performance and Robustness

> **Goal**: Maximize CPython efficiency without hiding boundaries.

Key takeaways:

- Cache and compilation reduce overhead.
- Async is opt-in and deterministic in sync paths.
- Specs are immutable for reproducibility.

Principles:

- Compiled execution plans + core caching (ADR-013/016).
- Thin adapters without hot-path reflection.
- AsyncInjector for I/O concurrency with deterministic sync path.
- Step retries/timeouts for recovery.
- Preserve Result boundaries.
- Immutable specs for stable cache keys and reproducibility.

---

## Connection Pool, Parallelism, and Resource Management

> **Goal**: Provide predictable resource usage and safe parallelism.

Key takeaways:

- Pools are provider-managed, not step-managed.
- `resource.*` metadata drives concurrency.
- Parallelism is explicit at each layer.

Notes:

- Pooling is configured in DI providers, not pipeline code.
- Adapters consume pooled clients and expose only `source.*` and `sink.*` metadata.
- Redis pool settings apply to Redis-protocol engines (for example, Dragonfly) when
  metadata/URIs still use `redis`.

| Resource    | Provider Config                  | Notes                                 |
| ----------- | -------------------------------- | ------------------------------------- |
| RDBMS       | `pool.size`, `pool.timeout_s`    | Reuse across steps via Injector scope |
| DolphinDB   | `pool.size`, `pool.keepalive_s`  | Session reuse                         |
| Redis/Kafka | `pool.size`, `pool.max_inflight` | Backpressure controls                 |

Rules:

- Pool lifetime follows scope (process or request).
- Do not create pools in steps; steps receive clients from DI.
- Record pool metrics (`obs.*`) and enforce `resource.concurrency`.
- Pooling lives in adapters/providers to keep core dependency-free.

Parallelism levels:

| Level            | Purpose                             | Notes             |
| ---------------- | ----------------------------------- | ----------------- |
| Graph-level      | orchestrator runs independent steps | scheduler-managed |
| Dependency-level | deterministic DI in sync            | ADR-014           |
| I/O-level        | AsyncInjector overlaps I/O          | ADR-010           |
| Compute-level    | Dask/Ray for heavy workloads        | distributed       |

Notes:

- Use Dask/Ray for CPU-bound fan-out.
- Keep shared resources isolated with scopes or external locks.
- Avoid implicit parallelism in the sync Injector.

---

## Backfill, Partitioning, Checkpoint, Retry

> **Goal**: Deterministic replay with explicit state and idempotency.

Backfill policy fields:

Defaults:

- `step='1d'`
- `mode='reprocess'`

| Field                   | Meaning                         | Notes                            |
| ----------------------- | ------------------------------- | -------------------------------- |
| `backfill.window`       | time range `start/end`          | store in `PipelineSpec.metadata` |
| `backfill.event_window` | event-time window               | event-driven replay              |
| `backfill.max_runs`     | cap                             | limits fan-out                   |
| `backfill.dedup_key`    | event id key                    | dedup                            |
| `backfill.late_policy`  | `drop`/`reprocess`/`quarantine` | guardrail                        |

Guardrails:

- Require idempotent sinks and checkpointed sources.
- Enforce `resource.concurrency`.
- Use `event_run_key` to avoid duplicates.
- Map to Airflow catchup, Dagster partitions, Prefect deployments, or DolphinScheduler complement.

Batch/stream unification (minimal):

| Mode        | Checkpoint          | Backfill                | Notes               |
| ----------- | ------------------- | ----------------------- | ------------------- |
| Batch       | partition watermark | `backfill.window`       | replay by partition |
| Micro-batch | offset + partition  | `backfill.event_window` | short windows       |
| Streaming   | offset only         | `backfill.event_window` | no full replay      |

Cross-mode validation (minimal):

| Check        | Batch           | Stream          | Pass  |
| ------------ | --------------- | --------------- | ----- |
| Window count | snapshot        | offset range    | match |
| Checksum     | window hash     | window hash     | match |
| Gap          | `pit.gap.count` | `pit.gap.count` | 0     |

Backfill adapter mapping:

| Orchestrator     | Mapping                                                                                                                                                                    | Notes                                          |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- |
| Airflow          | `catchup=True` when `backfill.window`/`event_window`; `max_active_runs` from `backfill.max_runs`; `pool`/`pool_slots` from `resource.queue`/`resource.concurrency` | pools limit fan-out                            |
| Dagster          | `DailyPartitionsDefinition(start_date, end_date)` from `backfill.window`                                                                                                   | partitions                                     |
| Prefect          | pass `backfill.*` as deployment parameters; create flow run with tag `backfill`                                                                                        | `get_client().create_flow_run_from_deployment` |
| DolphinScheduler | complement run with `processDefinitionCode`; `startParams=backfill.window`; `triggerType='complement'`; `maxRunning` from `backfill.max_runs`                  | version-specific                               |

Partitioning + checkpoint:

| Spec             | Fields                                           | Notes                                                                                                                                                       |
| ---------------- | ------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `PartitionSpec`  | `key`, `granularity`, `mode='batch'`, `timezone` | Airflow data intervals, Dagster partitions, Prefect schedules; streaming uses windowed partitions with watermarks; store in `PipelineSpec.metadata` |
| `CheckpointSpec` | `key`, `store`, `interval`, `metadata`           | store in Redis/PostgreSQL/object storage; streaming uses watermarks/offsets; attach in `StepSpec.metadata`                                                  |

Contract:

- `load(key)`
- `save(key, value)`

Rules:

- Task retries are local; pipeline re-runs are global.
- Exactly-once is a boundary contract, not a default guarantee.
- Idempotency key format: `run_id:step_name:partition`.
- Use upserts/dedup at storage boundaries.
- For Kafka/RabbitMQ, commit offsets only after durable writes.

### Capacity Estimation (Minimal)

- Storage capacity = daily rows * row size * retention days * replica count.
- Hot memory = hot partition data size * hot access ratio.
- Compute = peak QPS * avg latency / target concurrency.

### Partition and Index Tuning (Minimal)

- Partition core time-series tables by `date` + `sym` (or equivalent key).
- Size hash buckets roughly proportional to data nodes to avoid skew.
- For TSDB, set `sortKey` (or equivalent) to match primary query filters.
- Avoid excessive micro-partitions; target stable partition sizes.
