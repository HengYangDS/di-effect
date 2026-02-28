# Appendix M: Data Map Exports and Examples

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Provide minimal, portable export formats for data map and lineage.

Key takeaways:

- Export formats are adapter-owned; the core stays unchanged.
- Data map snapshots are dataset-centric, not code-centric.
- Minimal fields are sufficient for search, ownership, and lineage.

Export formats (minimal):

| Format            | Producer        | Consumer             | Use               | Notes                         |
| ----------------- | --------------- | -------------------- | ----------------- | ----------------------------- |
| JSON snapshot     | catalog adapter | UI/search/index      | data map snapshot | portable, diff-friendly       |
| OpenLineage event | lineage adapter | OpenLineage/DataHub  | run lineage       | dataset + job + run model     |
| Catalog ingest    | catalog adapter | OpenMetadata/DataHub | metadata registry | map `catalog.*` + `schema.*`  |
| Mermaid export    | graph exporter  | doc reviews          | human review      | derived from `inputs/outputs` |

Minimum fields (dataset-centric):

| Field                    | Source                      | Purpose                |
| ------------------------ | --------------------------- | ---------------------- |
| `dataset.id`             | `catalog.name` + namespace  | stable identifier      |
| `dataset.owner`          | `catalog.owner`             | data product ownership |
| `dataset.tier`           | `catalog.tier`              | access and SLO tiering |
| `dataset.classification` | `governance.classification` | privacy controls       |
| `schema.name`            | `schema.name`               | schema identity        |
| `schema.version`         | `schema.version`            | change tracking        |
| `inputs`/`outputs`       | `inputs/outputs`            | lineage edges          |
| `release.version`        | `release.version`           | provenance             |

Example: JSON data map snapshot (minimal)

```json
{
  "snapshot_time": "2026-01-28T00:00:00Z",
  "datasets": [
    {
      "id": "ds://gold/orders_detail",
      "owner": "data-platform",
      "tier": "gold",
      "region": "cn-hk",
      "classification": "pii",
      "schema": {"name": "orders_v2", "version": "2.1.0"},
      "inputs": ["ds://raw/orders"],
      "outputs": []
    }
  ],
  "lineage": [
    {
      "from": "ds://raw/orders",
      "to": "ds://gold/orders_detail",
      "pipeline": "orders_etl",
      "step": "transform",
      "release_version": "2.1.0"
    }
  ]
}
```

Notes:

- Keep dataset ids stable across releases.
- If code integrity is needed, capture `script.hash` via the script registry/audit events; keep data
  map snapshots dataset-centric.
- Store snapshots in the audit sink for reproducible governance queries.

---
