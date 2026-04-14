---
Status: stable
Date: 2026-04-14
---

# Access and Standards: Lineage Events

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-02.06 Lineage and Governance Event Format

Event types:

- `ingest`, `transform`, `publish`, `backfill`, `schema_change`.
- `quality_gate`, `access_grant`, `access_revoke`.

Event template (JSON):

```json
{
  "event_id": "evt_YYYYMMDD_001",
  "event_type": "transform",
  "ts": "YYYY-MM-DDTHH:MM:SSZ",
  "dataset_id": "ds://market/minute_rt",
  "schema": {"name": "minute_rt_v1", "version": "schema_version"},
  "producer": "dagster:minute_pipeline",
  "inputs": ["ds://market/tick_rt"],
  "outputs": ["ds://market/minute_rt"],
  "metrics": {"row_count": "row_count_value", "checksum": "md5:xxxx"},
  "result": "success"
}
```

Notes:

- Events sync to data map lineage and audit logs.
- `schema_change` must include reason and rollback window.