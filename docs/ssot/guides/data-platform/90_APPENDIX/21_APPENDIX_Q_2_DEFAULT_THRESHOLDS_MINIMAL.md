# Appendix Q.2: Default Thresholds (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Provide a minimal default threshold map for common signals.

| Signal                  | Default threshold key            | Suggested default  | Notes                          |
| ----------------------- | -------------------------------- | ------------------ | ------------------------------ |
| `data.freshness.s`      | `obs.freshness_sla_s`            | `3600`             | 1 hour, override per tier      |
| `data.cdc.lag_s`        | `obs.freshness_sla_s`            | `3600`             | align with freshness SLA       |
| `pit.gap.count`         | runbook threshold                | `0`                | block or freeze if > 0         |
| `source.failover.count` | runbook threshold                | `0`                | alert if > 0 in prod           |
| `source.degraded`       | `source.degrade.max_staleness_s` | `86400`            | only when degradation enabled  |
| `quality.pass`          | `quality.profile`                | `standard`         | profile controls threshold set |
| `data.volume.rows`      | `obs.volume.min/max`             | `min=1000,max=1e6` | adjust per dataset             |
| `lineage.coverage_pct`  | runbook threshold                | `0.95`             | gold tier default              |

Notes:

- These defaults are intentionally conservative.
- Use `catalog.tier` to override thresholds by tier.
- Treat any `source.failover.count > 0` as warn in dev/test and page in prod for gold tier datasets.

### Data-Type Quality Thresholds (Minimal)

> **Goal**: Provide starting thresholds by data type.

| Data type     | Primary check           | Suggested threshold   | Failure action     |
| ------------- | ----------------------- | --------------------- | ------------------ |
| tick/snapshot | dedupe ratio            | \<= 0.5%              | block publish      |
| tick/snapshot | time order              | \<= 0.1% out-of-order | replay window      |
| minute        | gap rate                | \<= 0.2%              | patch backfill     |
| daily         | row count drift         | \<= 2%                | quarantine window  |
| fundamentals  | null ratio (key fields) | \<= 0.5%              | block publish      |
| news          | dedupe ratio            | \<= 2%                | warn or quarantine |

Notes:

- Apply via `quality.profile`; avoid ad-hoc, per-pipeline overrides.
- Tighten thresholds for gold datasets; relax only with approval.

---
