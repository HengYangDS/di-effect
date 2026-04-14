---
Status: stable
Date: 2026-04-14
---

# Quality and Reliability: Quality Profiles and Drift

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-07.01 Data Quality Profiles and Drift Monitoring

Goal: monitor distribution drift beyond rule checks.

Profile metrics:

- completeness: null_ratio, missing_rate.
- consistency: key_uniqueness, referential_integrity.
- timeliness: freshness_s, latency_p99.
- distribution: mean/std/quantiles, PSI/KS.

Drift triggers (example):

| Metric             | Threshold                          | Action            |
| ------------------ | ---------------------------------- | ----------------- |
| PSI                | `policy.drift.psi_threshold`       | alert + observe   |
| KS                 | `policy.drift.ks_threshold`        | replay comparison |
| key quantile shift | `policy.drift.quantile_multiplier` | quarantine        |

Notes:

- Track drift by trading session.
- Gold datasets route drift into runbooks.
- Rule-level gate outcomes follow GOV-02.03 in
  [`quality-quality-gates.md`](quality-quality-gates.md).
- Resolve drift thresholds via domain policy and GOV-02.03 in
  [`quality-quality-gates.md`](quality-quality-gates.md) severity mapping.