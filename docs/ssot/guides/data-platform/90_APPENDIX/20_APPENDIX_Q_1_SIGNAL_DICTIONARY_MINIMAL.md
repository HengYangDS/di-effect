# Appendix Q.1: Signal Dictionary (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Standardize canary and acceptance signals with minimal scope.

| Signal                  | Meaning                | Source            | Typical use             |
| ----------------------- | ---------------------- | ----------------- | ----------------------- |
| `quality.pass`          | quality gate success   | quality adapter   | promotion gate          |
| `data.freshness.s`      | freshness lag seconds  | scheduler/adapter | canary/rollback guard   |
| `data.cdc.lag_s`        | CDC lag seconds        | CDC adapter       | canary/rollback guard   |
| `pit.gap.count`         | PIT gap count          | PIT runtime       | freeze + replay trigger |
| `source.failover.count` | number of failovers    | source adapter    | resilience tracking     |
| `source.degraded`       | degraded output flag   | source adapter    | alert + audit           |
| `data.volume.rows`      | row count              | IO manager        | drift detection         |
| `lineage.coverage_pct`  | lineage coverage ratio | lineage adapter   | catalog readiness       |
| `audit.degraded`        | audit pipeline health  | audit sink        | block promotion         |

Notes:

- Signals are emitted metrics, not metadata keys.
- Thresholds live in metadata (`obs.*`, `sla.*`) and in runbooks.

---
