# Pipeline Validation - Optional

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Orchestration Adapters](../03_ADAPTERS.md)

> **Goal**: Validate DAG integrity before export.

Key takeaways:

- Validation stays in the extension layer.
- Topological order is reused for local runs.
- Errors are deterministic and explicit.

```python
pipeline_meta = {
    "catalog.name": "orders_core",
    "catalog.owner": "data-platform",
    "catalog.tier": "gold",
    "ownership.team": "data-platform",
    "ownership.contact": "#oncall-data",
    "audit.sink": "openlineage",
    "lineage.emit": True,
    "quality.profile": "standard",
    "trigger.type": "event",
    "trigger.source": "dataset",
    "trigger.event": "ds://orders_raw",
    "obs.freshness_sla_s": 7200,
    "backfill.window": "2024-01-01/2024-01-31",
    "backfill.event_window": "PT6H",
    "backfill.max_runs": 24,
    "backfill.dedup_key": "event_id",
    "backfill.late_policy": "quarantine",
    "partition.key": "ds",
    "partition.granularity": "day",
    "partition.strategy": "time",
    "partition.timezone": "UTC",
    "governance.classification": "pii",
    "governance.region": "cn-hk",
    "lifecycle.retention_days": 90,
    "lifecycle.archive_uri": "s3://archive/orders",
    "release.version": "2.1.0",
    "sla.max_duration_s": 3600,
}

from di_effect_data.metadata_keys import DDB_DATABASE
from di_effect_data.metadata_keys import DDB_PARAMS
from di_effect_data.metadata_keys import DDB_TARGET_TABLE
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_MODE
from di_effect_data.metadata_keys import SQL_PARAMS

step_meta = {
    "quality.checks": ["row_count", "schema"],
    "quality.severity": "fail",
    "checkpoint.key": "orders:extract",
    "checkpoint.store.type": "redis",
    "checkpoint.store.uri": "redis://checkpoint:6379/0",
    "checkpoint.interval": 1000,
    "resource.uri": "res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
    SQL_DIALECT: "postgres",
    SQL_MODE: "extract",
    SQL_PARAMS: {"ds": "2024-01-01"},
    "source.type": "rdbms",
    "source.table": "orders",
    "sink.type": "file",
    "sink.path": "/data/orders_snapshot.parquet",
    "sink.format": "parquet",
    "cache.enabled": True,
    "cache.key": "orders:transform:2024-01-01",
    "cache.store": "redis",
    "cache.ttl_s": 3600,
    "obs.volume.min": 1000,
    "obs.volume.max": 1000000,
    "obs.drift.method": "psi",
    "obs.drift.threshold": 0.2,
    "resource.cpu": 2.0,
    "resource.memory_mb": 4096,
    "resource.queue": "etl-heavy",
    "resource.concurrency": 8,
    "schema.name": "orders_v2",
    "schema.version": "2.1.0",
    "schema.compatibility": "backward",
    "schema.format": "arrow",
    "schema.registry": "datahub",
    "governance.redact_keys": ["ssn", "email"],
}
```

For DolphinDB-specific metadata, use a dedicated step payload:

```python
ddb_step_meta = {
    "resource.uri": "res://di-effect/examples/ddb/examples/orders/derive_orders@v1",
    DDB_DATABASE: "dfs://dwd",
    DDB_TARGET_TABLE: "orders_detail",
    DDB_PARAMS: {"src_table": "orders"},
}
```

Notes:

- Keep validation in the extension layer, not core.
- Use the returned order for local execution.
- Place `validate_spec` in a shared module (for example `di_effect_data.validation`).
