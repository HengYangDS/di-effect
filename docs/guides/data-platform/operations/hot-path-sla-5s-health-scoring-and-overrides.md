# Data Platform - Operations Runbook - Hot Path Health Scoring and Overrides

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA (5s)](hot-path-sla-5s.md)
- **Back**: [Data Platform - Operations Runbook - Hot Path SLA (5s)](hot-path-sla-5s.md)

Health scoring, override workflow, and local tooling notes extracted from the hot-path SLA runbook.

## Contents

- [Dataset Health Score](#dataset-health-score)
- [Health Override Usage (Local)](#health-override-usage-local)

______________________________________________________________________

## Dataset Health Score

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](hot-path-sla-5s.md)

> **Goal**: Provide a single numeric health signal for dashboards and policy gating.

Inputs (minimum set):

- `hot.e2e_latency_ms` p99 vs `obs.freshness_sla_s`
- `hot.minute_publish_delay_ms` p99 vs `obs.freshness_sla_s`
- `quality.pass` and `quality.error_rate`
- `patch.backlog_rows` vs dataset backlog limit
- `lineage_coverage_pct` or `completeness_pct`

Scoring rubric (default weights):

| Component | Weight | Mapping (0..1)                                                            |
| --------- | ------ | ------------------------------------------------------------------------- |
| Latency   | 0.30   | 1 if p99 \<= SLA, linear to 0 at 2x SLA                                   |
| Freshness | 0.25   | 1 if publish_delay \<= SLA, linear to 0 at 2x SLA                         |
| Quality   | 0.25   | 0 if `quality.pass=false`, else `1 - min(1, error_rate / max_error_rate)` |
| Backlog   | 0.10   | `1 - min(1, backlog_rows / backlog_limit)`                                |
| Coverage  | 0.10   | `lineage_coverage_pct` (or `completeness_pct`)                            |

Score calculation (example):

- `score = round(100 * sum(component * weight), 0)`
- If `quality.pass=false` or PIT invariant fails, force `score=0`.

Status mapping (defaults):

| Tier   | Green | Yellow | Red  |
| ------ | ----- | ------ | ---- |
| Gold   | >= 90 | 75-89  | < 75 |
| Silver | >= 85 | 70-84  | < 70 |
| Bronze | >= 80 | 65-79  | < 65 |

Payload fields (data map update):

```json
{
  "dataset_id": "ds://market/minute_rt",
  "health_score": 92,
  "health_components": {
    "latency": 0.96,
    "freshness": 0.94,
    "quality": 1.0,
    "backlog": 0.88,
    "coverage": 0.98
  },
  "health_status": "green",
  "catalog_tier": "gold",
  "last_refresh_ts": "2026-02-10T03:10:00Z",
  "release_version": "2026.1",
  "ownership_team": "platform"
}
```

Usage rules:

- Use `health_score` for dashboard ranking and override review.
- Tie `health_status` to `status` in the data map; red status triggers P1 or P2 based on tier.
- Dataset owners can override weights only with governance approval.
- If the dataset has no patch tables, drop the backlog component and renormalize weights.

______________________________________________________________________

## Health Override Usage (Local)

> **Goal**: Generate and apply health overrides for data map snapshots.

Workflow (minimal):

- Quick path (overrides + snapshot): `python -m tools.data_map.scripts.run_local`

- Serve the local API (optional): `python -m tools.data_map.scripts.run_local --serve --port 8000`

- Manual override flow:

  - Generate overrides: `python -m tools.data_map.scripts.generate_health_overrides`
  - Apply overrides: set `DI_EFFECT_DATA_MAP_HEALTH_PATH` to a JSON/TOML file (for example
    `var/tools/data_map/health_overrides.json`) and run
    `python -m tools.data_map.scripts.generate_snapshot`

- Seed overrides:
  [`examples/governance_and_quality/data_map_health_overrides.sample.toml`](../../../../examples/governance_and_quality/data_map_health_overrides.sample.toml)

Schema reference:
[Data Map Health Extension (Optional)](../appendix.md#data-map-health-extension-optional).
Governance anchor:
[Data Map Health Extensions - Hot
Path](../governance-observability.md#data-map-health-extensions---hot-path).
