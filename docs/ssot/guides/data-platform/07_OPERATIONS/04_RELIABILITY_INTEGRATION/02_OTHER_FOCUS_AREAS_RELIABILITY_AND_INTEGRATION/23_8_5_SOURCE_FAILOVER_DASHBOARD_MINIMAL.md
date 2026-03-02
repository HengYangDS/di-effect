# Source Failover Dashboard (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Make failover/degradation visible at a glance.

Panels (minimal):

| Panel                  | Signal(s)                                              | Target           | Notes                          |
| ---------------------- | ------------------------------------------------------ | ---------------- | ------------------------------ |
| Failover count         | `source.failover.count`                                | 0 in prod (gold) | group by dataset + tier        |
| Active degradation     | `source.degraded`                                      | false            | show active degraded datasets  |
| Freshness vs max stale | `data.freshness.s` vs `source.degrade.max_staleness_s` | \<= 100%         | for degraded outputs only      |
| Freshness lag          | `data.freshness.s` vs `obs.freshness_sla_s`            | \<= SLA          | overlay SLA band               |
| Quality signal         | `quality.pass`                                         | true             | correlate with failover events |

Notes:

- Filter by `catalog.tier`, `ownership.team`, and `release.version`.
- Annotate with audit events (`source.failover`, `source.degraded`) for context.
- Incident template: [Data Platform - Operations Runbook - Incident Template
  (Minimal)](../../06_INCIDENT_TEMPLATE.md).

Minimal Grafana panel snippet (illustrative):

```json
{
  "title": "Source Failover Count",
  "type": "timeseries",
  "targets": [
    {
      "expr": "sum by (dataset, tier) (source_failover_count)",
      "legendFormat": "{{dataset}}/{{tier}}"
    }
  ],
  "fieldConfig": {
    "defaults": {
      "thresholds": {
        "mode": "absolute",
        "steps": [
          {"color": "green", "value": null},
          {"color": "yellow", "value": 1},
          {"color": "red", "value": 2}
        ]
      }
    }
  }
}
```

Notes:

- Replace `source_failover_count` with your metrics backend naming.
- Use labels for `catalog.tier` and `ownership.team`.
