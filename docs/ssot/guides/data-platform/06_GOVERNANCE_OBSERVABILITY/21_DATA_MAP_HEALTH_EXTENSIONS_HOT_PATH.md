# Data Map Health Extensions - Hot Path

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and
  Observability](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Add hot path SLA health signals to the data map without changing policy keys.

Key takeaways:

- These fields extend the data map snapshot and do not belong to the policy registry.
- `health_score` and `health_status` are derived from the hot path runbook.
- The data map stores the latest snapshot only; raw time-series live in monitoring.

Suggested extension fields:

| Field                         | Meaning                                                       | Source                           |
| ----------------------------- | ------------------------------------------------------------- | -------------------------------- |
| `health_score`                | 0-100 composite score                                         | runbook calculation              |
| `health_status`               | green/yellow/red                                              | tier thresholds                  |
| `health_components`           | component scores (latency/freshness/quality/backlog/coverage) | runbook calculation              |
| `hot_e2e_latency_p99_ms`      | p99 end-to-end latency                                        | monitoring                       |
| `minute_publish_delay_p99_ms` | p99 minute publish delay                                      | monitoring                       |
| `patch_backlog_rows`          | patch backlog size                                            | monitoring                       |
| `backlog_limit_rows`          | dataset backlog cap                                           | catalog config                   |
| `freshness_sla_s`             | dataset SLA                                                   | metadata (`obs.freshness_sla_s`) |
| `last_degradation_step`       | last applied degrade step                                     | audit events                     |
| `last_backfill_window`        | most recent backfill window                                   | audit events                     |

Example (data map snapshot extension):

```json
{
  "id": "ds://market/minute_rt",
  "tier": "gold",
  "health_score": 92,
  "health_status": "green",
  "health_components": {
    "latency": 0.96,
    "freshness": 0.94,
    "quality": 1.0,
    "backlog": 0.88,
    "coverage": 0.98
  },
  "hot_e2e_latency_p99_ms": 3800,
  "minute_publish_delay_p99_ms": 4200,
  "patch_backlog_rows": 12000,
  "backlog_limit_rows": 100000,
  "freshness_sla_s": 5,
  "last_degradation_step": "watermark_increase",
  "last_backfill_window": "2026-02-10T03:00:00Z/2026-02-10T03:10:00Z"
}
```

Update rules (minimum):

- Update on P1/P2 incidents, degradation changes, backfill completion, and daily close.
- Keep `health_status` aligned with `catalog.status` in the data map.
- Store raw time-series in monitoring; keep only the latest snapshot in the data map.

---

## Catalog/Data Map Config Example (Minimal)

> **Goal**: Show where `backlog_limit_rows` and optional health weight overrides live.

Example (data map settings store):

```json
{
  "datasets": {
    "ds://market/minute_rt": {
      "backlog_limit_rows": 100000,
      "health_weights": {
        "latency": 0.30,
        "freshness": 0.25,
        "quality": 0.25,
        "backlog": 0.10,
        "coverage": 0.10
      }
    },
    "ds://market/minute_enriched": {
      "backlog_limit_rows": 300000
    }
  }
}
```

Notes:

- If `health_weights` is omitted, use the runbook defaults.
- Changes are owned by platform/governance and audited like SLO overrides.
- Local tooling can merge health overrides via `DI_EFFECT_DATA_MAP_HEALTH_PATH` in
  `python -m tools.data_map.scripts.generate_snapshot` (JSON/TOML supported).
- Sample overrides: `examples/governance_and_quality/data_map_health_overrides.sample.toml`.
- Generator: `python -m tools.data_map.scripts.generate_health_overrides`.

Operational anchor:
[Data Platform - Operations Runbook - Hot Path SLA
(5s)](../07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md). Schema
reference: [Data Map Health Extension
(Optional)](../90_APPENDIX/16_DATA_MAP_HEALTH_EXTENSION_OPTIONAL.md).
