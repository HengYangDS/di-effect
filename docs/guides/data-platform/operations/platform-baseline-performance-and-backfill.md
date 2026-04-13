# Data Platform - Operations Runbook - Performance and Backfill

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Data Platform - Operations Runbook - Platform Baseline](platform-baseline.md)
- **Back**: [Data Platform - Operations Runbook - Platform Baseline](platform-baseline.md)

Performance, replay, backfill, checkpoint, and capacity guidance extracted from the platform baseline runbook.

______________________________________________________________________

## Contents

- [Performance and Robustness](#performance-and-robustness)
- [Connection Pool, Parallelism, and Resource
  Management](#connection-pool-parallelism-and-resource-management)
- [Backfill, Partitioning, Checkpoint, Retry](#backfill-partitioning-checkpoint-retry)

______________________________________________________________________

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

______________________________________________________________________

## Connection Pool, Parallelism, and Resource Management

> **Goal**: Provide predictable resource usage and safe parallelism.

Key takeaways:

- Pools are provider-managed, not step-managed.
- `resource.*` metadata drives concurrency.
- Parallelism is explicit at each layer.

Notes:

- Pooling is configured in DI providers, not pipeline code.
- Adapters consume pooled clients and expose only `source.*` and `sink.*` metadata.
- Redis pool settings apply to Redis-protocol engines (for example, Dragonfly) when metadata/URIs
  still use `redis`.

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

______________________________________________________________________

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

| Orchestrator     | Mapping                                                                                                                                                            | Notes                                          |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------- |
| Airflow          | `catchup=True` when `backfill.window`/`event_window`; `max_active_runs` from `backfill.max_runs`; `pool`/`pool_slots` from `resource.queue`/`resource.concurrency` | pools limit fan-out                            |
| Dagster          | `DailyPartitionsDefinition(start_date, end_date)` from `backfill.window`                                                                                           | partitions                                     |
| Prefect          | pass `backfill.*` as deployment parameters; create flow run with tag `backfill`                                                                                    | `get_client().create_flow_run_from_deployment` |
| DolphinScheduler | complement run with `processDefinitionCode`; `startParams=backfill.window`; `triggerType='complement'`; `maxRunning` from `backfill.max_runs`                      | version-specific                               |

### Replay/Patch/Revise Job Report Template (Minimal)

> **Goal**: Standardize replay, patch, and revision job evidence.

Job types:

| Type   | Trigger              | Goal               | Resource pool |
| ------ | -------------------- | ------------------ | ------------- |
| replay | historical recompute | window consistency | batch         |
| patch  | late-event repair    | L1/L2 correction   | patch         |
| revise | logic change         | versioned outputs  | batch         |

Required fields (minimum):

- `run_id`, `dataset_id`, `window_start`, `window_end`
- `job_type`, `priority`, `dry_run`, `approval_id`
- `target_schema`, `target_version`, `result_uri`

Report payload (example):

```json
{
  "run_id": "replay_20260210_001",
  "dataset_id": "ds://market/minute_rt",
  "window": {"start": "2026-02-01", "end": "2026-02-07"},
  "rows_in": 120000000,
  "rows_out": 119998000,
  "pit_gap_count": 0,
  "quality_pass": true,
  "diff_count": 12,
  "checksum": "md5:xxxx",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- Replay/patch jobs must not use the L1 hot path pool.
- Revision jobs keep old versions until rollback windows close.

Partitioning + checkpoint:

| Spec             | Fields                                           | Notes                                                                                                                                               |
| ---------------- | ------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| `PartitionSpec`  | `key`, `granularity`, `mode='batch'`, `timezone` | Airflow data intervals, Dagster partitions, Prefect schedules; streaming uses windowed partitions with watermarks; store in `PipelineSpec.metadata` |
| `CheckpointSpec` | `key`, `store`, `interval`, `metadata`           | store in Redis/PostgreSQL/object storage; streaming uses watermarks/offsets; attach in `StepSpec.metadata`                                          |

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

- Storage capacity = daily rows *row size* retention days * replica count.
- Hot memory = hot partition data size * hot access ratio.
- Compute = peak QPS * avg latency / target concurrency.

### Multi-Tenant Cost Allocation and Capacity Forecast (Minimal)

> **Goal**: Keep cost attribution and forecasting consistent across tenants.

Suggested billing tags (not policy keys):

- `tenant_id`, `cost_center`, `workload_type`, `dataset.tier`

Allocation formulas (illustrative):

- `compute_cost = cpu_core_hours * price_cpu + mem_gb_hours * price_mem`
- `storage_cost = hot_gb_month * price_hot + cold_gb_month * price_cold`
- `network_cost = egress_gb * price_egress`

Capacity forecast (illustrative):

- `daily_ingest_gb = rows_per_day * avg_row_bytes / 1e9`
- `storage_gb = daily_ingest_gb * retention_days * replica_factor / compression_ratio`
- `peak_write_mb_s = peak_rows_s * avg_row_bytes / 1e6`

Notes:

- L1 hot path resources are billed separately; avoid shared pools with research.
- Include 20-30% headroom for peak volatility windows.

### Partition and Index Tuning (Minimal)

- Partition core time-series tables by `date` + `sym` (or equivalent key).
- Size hash buckets roughly proportional to data nodes to avoid skew.
- For TSDB, set `sortKey` (or equivalent) to match primary query filters.
- Avoid excessive micro-partitions; target stable partition sizes.
