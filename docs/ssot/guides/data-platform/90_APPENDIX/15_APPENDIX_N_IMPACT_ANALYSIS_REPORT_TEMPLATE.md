# Appendix N: Impact Analysis Report Template

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Provide a minimal, auditable template for change impact reviews.

Key takeaways:

- Reports are metadata-driven; no script content required.
- Store reports in the audit sink for traceability.
- Use the same format across environments.

Impact report fields (minimal):

| Field                 | Type              | Purpose                         |
| --------------------- | ----------------- | ------------------------------- |
| `change_id`           | str               | unique change reference         |
| `pipeline`            | str               | pipeline name                   |
| `release.version`     | str               | release being promoted          |
| `impact_score`        | int               | blast radius score              |
| `risk_level`          | enum              | low/medium/high                 |
| `schema_change`       | bool              | schema compatibility impact     |
| `lineage_delta`       | Dict[str, object] | added/removed edges             |
| `downstream_datasets` | List[str]         | impacted datasets               |
| `approval.required`   | List[str]         | owners/roles to approve         |
| `replay.window`       | str               | replay window if needed         |
| `evidence`            | List[str]         | links to diffs, checks, reports |

Example (JSON):

```json
{
  "change_id": "chg-2026-01-28-001",
  "pipeline": "orders_etl",
  "release.version": "2.2.0",
  "impact_score": 18,
  "risk_level": "medium",
  "schema_change": true,
  "lineage_delta": {"added": ["ds://gold/orders_detail"], "removed": []},
  "downstream_datasets": ["ds://gold/orders_report"],
  "approval.required": ["role:platform"],
  "replay.window": "2026-01-01/2026-01-07",
  "evidence": ["lineage-diff-2026-01-28.json", "quality-report-2026-01-28.json"]
}
```

Automation flow (minimal):

| Input            | Source                   | Output                | Notes             |
| ---------------- | ------------------------ | --------------------- | ----------------- |
| metadata diff    | registry + pipeline      | normalized diff       | key-level changes |
| lineage snapshot | catalog + lineage export | downstream graph      | dataset-centric   |
| SLA/tier profile | `catalog.tier` + policy  | risk thresholds       | per tier rules    |
| impact rules     | governance policy        | approval requirements | roles + owners    |

Pseudo workflow:

```text
diff = load_metadata_diff(before.json, after.json)
lineage = load_lineage_snapshot(lineage.json)
score = compute_impact_score(diff, lineage, tier_profile)
report = build_impact_report(diff, lineage, score)
store(report, audit_sink)
```

Notes:

- `impact_score` thresholds align with the governance section in 06_GOVERNANCE_OBSERVABILITY.md.
- Use `release.version` plus the script registry hash (`script.hash`) in audit payloads to pin
  reproducibility.

### Appendix N.1: Data Map Snapshot Schema (Minimal)

> **Goal**: Provide a minimal JSON schema for data map snapshots.

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "title": "DataMapSnapshot",
  "type": "object",
  "required": ["snapshot_time", "datasets", "lineage"],
  "properties": {
    "snapshot_time": {"type": "string", "format": "date-time"},
    "release_version": {"type": "string"},
    "datasets": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["id", "owner", "tier", "schema", "inputs", "outputs"],
        "properties": {
          "id": {"type": "string"},
          "owner": {"type": "string"},
          "tier": {"type": "string"},
          "region": {"type": "string"},
          "classification": {"type": "string"},
          "schema": {
            "type": "object",
            "required": ["name", "version"],
            "properties": {
              "name": {"type": "string"},
              "version": {"type": "string"}
            }
          },
          "inputs": {"type": "array", "items": {"type": "string"}},
          "outputs": {"type": "array", "items": {"type": "string"}}
        }
      }
    },
    "lineage": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["from", "to", "pipeline", "step"],
        "properties": {
          "from": {"type": "string"},
          "to": {"type": "string"},
          "pipeline": {"type": "string"},
          "step": {"type": "string"},
          "release_version": {"type": "string"}
        }
      }
    }
  }
}
```

Notes:

- Schema is intentionally minimal; extensions add fields without breaking compatibility.

Recommended dataset fields (minimal):

- `region` (data residency, for example, `cn-hk`)
- `partition` (for example, `date+sym`)
- `sla.freshness_s` (mirrors `obs.freshness_sla_s`)
- `lifecycle.retention_days`
- `lineage.inputs`/`lineage.outputs`

Notes:

- Missing required fields in production should block promotion.
- `health.*` fields are computed and should not be manually edited.

---
