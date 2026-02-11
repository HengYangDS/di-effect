# 02 Access and Standards: Lineage Events

## 2.6 Lineage and Governance Event Format

Event types:

- `ingest`, `transform`, `publish`, `backfill`, `schema_change`.
- `quality_gate`, `access_grant`, `access_revoke`.

Event template (JSON):

```json
{
  "event_id": "evt_20260210_001",
  "event_type": "transform",
  "ts": "2026-02-10T12:00:00Z",
  "dataset_id": "ds://market/minute_rt",
  "schema": {"name": "minute_rt_v1", "version": "1.0.0"},
  "producer": "dagster:minute_pipeline",
  "inputs": ["ds://market/tick_rt"],
  "outputs": ["ds://market/minute_rt"],
  "metrics": {"row_count": 1200000, "checksum": "md5:xxxx"},
  "result": "success"
}
```

Notes:

- Events sync to data map lineage and audit logs.
- `schema_change` must include reason and rollback window.
