# Data Quality Profiling and Drift Monitoring - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and
  Observability](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Track distribution changes beyond rule-based checks.

Key takeaways:

- Profile completeness, consistency, latency, and distribution drift.
- Drift checks are attached via `obs.drift.method` and `obs.drift.threshold`.

Profile signals (minimum):

- completeness: `null_ratio`, `missing_rate`
- consistency: `key_uniqueness`, `referential_integrity`
- timeliness: `data.freshness.s`, `hot.e2e_latency_ms`
- distribution: mean/std/quantiles + `psi`/`ks`

Drift triggers (example):

| Metric             | Threshold     | Action            |
| ------------------ | ------------- | ----------------- |
| PSI                | > 0.2         | alert + observe   |
| KS                 | > 0.1         | replay comparison |
| key quantile shift | > 2x baseline | quarantine window |

Notes:

- Compute drift by trading day or session.
- Gold datasets route drift breaches into the hot path runbook.
