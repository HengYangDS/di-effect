# 07 Quality and Reliability: Quality Profiles and Drift

## 7.1 Data Quality Profiles and Drift Monitoring

Goal: monitor distribution drift beyond rule checks.

Profile metrics:

- completeness: null_ratio, missing_rate.
- consistency: key_uniqueness, referential_integrity.
- timeliness: freshness_s, latency_p99.
- distribution: mean/std/quantiles, PSI/KS.

Drift triggers (example):

| Metric | Threshold | Action |
| --- | --- | --- |
| PSI | > 0.2 | alert + observe |
| KS | > 0.1 | replay comparison |
| key quantile shift | > 2x baseline | quarantine |

Notes:

- Track drift by trading session.
- Gold datasets route drift into runbooks.
- Rule-level gate outcomes follow 2.3.
