# 10. Orchestrator Differences - Quick

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

| Orchestrator     | Limitation                | Impact            | Workaround               |
| ---------------- | ------------------------- | ----------------- | ------------------------ |
| Airflow          | dataset lineage is coarse | fewer edges       | use `Dataset` ids        |
| Dagster          | asset checks required     | extra config      | define check assets      |
| Prefect          | retries per task          | no DAG-level      | keep retries low         |
| DolphinScheduler | limited datasets          | no native lineage | external lineage adapter |

Behavior contract (minimal):

| Aspect      | Rule                       | Policy keys                       | Failure mode  |
| ----------- | -------------------------- | --------------------------------- | ------------- |
| Idempotency | sinks honor `sink.mode`    | `sink.mode`, `backfill.dedup_key` | fail fast     |
| Checkpoint  | resume with `checkpoint.*` | `checkpoint.*`                    | safe replay   |
| Schema      | validate on read/write     | `schema.*`                        | block         |
| Metrics     | emit `obs.*`               | `obs.*`                           | warn          |
| Timeouts    | explicit in config         | `source.params`                   | retry/timeout |

Error taxonomy (connector-level):

| Error class   | Examples               | Action             | Retry profile |
| ------------- | ---------------------- | ------------------ | ------------- |
| Transient IO  | network reset, timeout | retry              | fast          |
| Rate limit    | throttling, 429        | retry with backoff | slow          |
| Auth          | expired token, denied  | fail fast          | none          |
| Data contract | schema mismatch        | fail fast          | none          |
| Conflict      | duplicate key on merge | idempotent retry   | bounded       |
| Corruption    | checksum mismatch      | quarantine         | none          |

Retry/backoff profiles (adapter-owned):

| Profile | Backoff              | Max attempts | Use case             |
| ------- | -------------------- | ------------ | -------------------- |
| fast    | exponential + jitter | 3            | transient IO         |
| slow    | exponential + jitter | 6            | rate limit           |
| bounded | linear + jitter      | 2            | idempotent conflicts |
| none    | no retry             | 0            | contract/auth        |

Notes:

- Configure profile via `source.params.retry_profile` or `SQL_PARAMS["retry_profile"]`.
- Connector retries handle transient IO; orchestrator retries handle step-level failure.
- Avoid double-retry: if connector retries, keep orchestrator retries low.
- Retry only after idempotent write or with `backfill.dedup_key`.

Retry profile config (minimal):

```python
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_PARAMS

retry_profile_override = {
    "steps": [
        {
            "name": "extract_orders",
            "metadata": {
                "source.type": "rdbms",
                "resource.uri": "res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
                SQL_DIALECT: "postgres",
                SQL_PARAMS: {"retry_profile": "slow"},
            },
        },
        {
            "name": "load_orders",
            "metadata": {
                "sink.type": "duckdb",
                "sink.table": "orders_detail",
                "sink.mode": "merge",
                "backfill.dedup_key": "order_id",
                "source.params": {"retry_profile": "bounded"},
            },
        },
    ]
}
```

Capability matrix (minimal):

| Capability  | Source        | Sink          | Notes              |
| ----------- | ------------- | ------------- | ------------------ |
| Incremental | watermark     | merge         | required for large |
| Partitioned | `partition.*` | `partition.*` | required           |
| Bulk load   | batch fetch   | bulk write    | optional           |
| Pushdown    | predicates    | n/a           | prefer             |

Connector capability matrix (by source/sink):

| System    | Incremental | Idempotent | Replay  | Notes                          |
| --------- | ----------- | ---------- | ------- | ------------------------------ |
| RDBMS     | yes         | yes        | window  | use `resource.uri` + watermark |
| S3/File   | partial     | yes        | window  | rely on partitioning           |
| API       | partial     | no         | bounded | rate limits                    |
| FTP       | no          | no         | manual  | extract-only                   |
| DuckDB    | n/a         | yes        | window  | local sink                     |
| DolphinDB | yes         | yes        | window  | `DDB_*` scripts                |

Acceptance checklist (end-to-end):

| Check     | Signal                | Scope     | Pass          |
| --------- | --------------------- | --------- | ------------- |
| Row count | `obs.volume.min/max`  | partition | within bounds |
| Checksum  | hash diff             | window    | match         |
| Latency   | `data.freshness.s`    | pipeline  | \<= SLA       |
| Drift     | `obs.drift.threshold` | window    | \<= threshold |
| Replay    | `backfill.window`     | window    | consistent    |

Connector test checklist:

- Deterministic row counts and checksums.
- Idempotent writes for retries.
- Checkpoint resume within window.
- Error classification mapping validated.
- Lineage emission on success.
