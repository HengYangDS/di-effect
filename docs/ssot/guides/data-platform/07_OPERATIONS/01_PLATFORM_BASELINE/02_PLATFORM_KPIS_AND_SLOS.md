# Platform KPIs and SLOs

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Tie platform health to observable contracts.

Key takeaways:

- Metrics are policy-driven and adapter-emitted.
- Targets vary by environment, but names stay stable.
- Exceptions are time-bound and auditable.

| Metric                | Signal/Source                                                        | Dev/Test/Prod Target                              | Notes                                       |
| --------------------- | -------------------------------------------------------------------- | ------------------------------------------------- | ------------------------------------------- |
| Freshness SLA         | `data.freshness.s` (scheduler lag; threshold: `obs.freshness_sla_s`) | Dev: best-effort; Test: \<= 2x SLA; Prod: \<= SLA | Derived from hooks and audit events         |
| Success rate          | `pipeline.run.count` + `step.completed` (orchestrator)               | Dev >= 95%; Test >= 98%; Prod >= 99%              | Avoid high-cardinality tags beyond `run_id` |
| Data volume           | `data.volume.rows` (bounds: `obs.volume.min` / `obs.volume.max`)     | in bounds                                         | Bounds defined in metadata                  |
| Quality pass          | `quality.pass` (quality adapter)                                     | Dev >= 90%; Test >= 95%; Prod >= 99%              | Fail or warn by policy                      |
| Audit completeness    | `audit.degraded` (audit sink)                                        | Dev warn; Test warn; Prod 0                       | Prod is fail-fast                           |
| Catalog refresh lag   | `catalog.refresh.lag_s` (catalog adapter)                            | Dev best-effort; Test \<= 2x SLA; Prod \<= SLA    | Data map staleness signal                   |
| Lineage refresh lag   | `lineage.refresh.lag_s` (lineage adapter)                            | Dev best-effort; Test \<= 2x SLA; Prod \<= SLA    | Data map staleness signal                   |
| Data map UI p95       | `data.map.ui.p95_ms` (UI)                                            | Dev \<= 1500; Test \<= 1200; Prod \<= 800         | UI SLO for map usability                    |
| Data map rebuild cost | `data.map.rebuild.cost` (index job)                                  | Dev warn; Test \<= budget; Prod \<= budget        | cost cap per rebuild                        |

Notes:

- Metrics listed here are emitted signals; thresholds and policy bounds live in metadata keys.
- Tier-based expectations are defined in Tier-to-Threshold Matrix (Minimal) (see
  [Tier-to-Threshold Matrix (Minimal)](../../90_APPENDIX/22_TIER_TO_THRESHOLD_MATRIX_MINIMAL.md)).
