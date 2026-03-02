# Observability Metric Names - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and
  Observability](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Keep cross-system metrics queryable with stable names.

Key takeaways:

- Metric names are stable across systems.
- High-cardinality tags are intentionally limited.
- Hooks emit metrics; adapters map to local systems.
- Governance and observability stay anchored to the same reference substrate.

| Metric               | Source          | Notes                       |
| -------------------- | --------------- | --------------------------- |
| `pipeline.run.count` | orchestrator    | tagged by `release.version` |
| `step.duration_ms`   | runtime         | per step                    |
| `data.volume.rows`   | IO manager      | per dataset                 |
| `data.freshness.s`   | scheduler       | SLA check                   |
| `data.cdc.lag_s`     | CDC adapter     | lag in seconds              |
| `pit.gap.count`      | PIT runtime     | gaps in history             |
| `quality.pass`       | quality adapter | boolean                     |
| `audit.degraded`     | audit sink      | audit pipeline health       |
| `resource.pool.util` | provider        | connections in use          |

Notes:

- Emit through hooks.
- Avoid high-cardinality tags beyond `run_id` and `step.name`.
- Metric names are emitted signals (not metadata keys) and do not require registry entries.
