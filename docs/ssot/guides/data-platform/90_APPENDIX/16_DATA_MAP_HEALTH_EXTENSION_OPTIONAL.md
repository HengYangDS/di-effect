# Data Map Health Extension (Optional)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Appendix](../90_APPENDIX.md)

> **Goal**: Provide an optional health extension for hot path datasets.

Key takeaways:

- This extension lives in data map snapshots, not the policy registry.
- Use it for the latest status only; time series remain in monitoring.
- Align with the hot path SLA runbook scoring model.

Extension schema (dataset fields):

```json
{
  "health_score": {"type": "integer", "minimum": 0, "maximum": 100},
  "health_status": {"type": "string", "enum": ["green", "yellow", "red"]},
  "health_components": {
    "type": "object",
    "properties": {
      "latency": {"type": "number", "minimum": 0, "maximum": 1},
      "freshness": {"type": "number", "minimum": 0, "maximum": 1},
      "quality": {"type": "number", "minimum": 0, "maximum": 1},
      "backlog": {"type": "number", "minimum": 0, "maximum": 1},
      "coverage": {"type": "number", "minimum": 0, "maximum": 1}
    }
  },
  "hot_e2e_latency_p99_ms": {"type": "integer", "minimum": 0},
  "minute_publish_delay_p99_ms": {"type": "integer", "minimum": 0},
  "patch_backlog_rows": {"type": "integer", "minimum": 0},
  "backlog_limit_rows": {"type": "integer", "minimum": 0},
  "freshness_sla_s": {"type": "integer", "minimum": 0},
  "last_degradation_step": {"type": "string"},
  "last_backfill_window": {"type": "string"}
}
```

Notes:

- `freshness_sla_s` mirrors `obs.freshness_sla_s` for convenience in the data map UI.
- `backlog_limit_rows` should be defined in catalog config or data map settings, not metadata keys.
- For hot path guidance, see
  [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md).
