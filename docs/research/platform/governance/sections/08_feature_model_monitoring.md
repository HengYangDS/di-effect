# 08 ML and Research Governance: Feature and Model Monitoring

## 8.1 Feature Store and Model Monitoring Loop

Goal: maintain online/offline feature consistency and model stability.

Feature metadata:

| Field | Meaning | Example |
| --- | --- | --- |
| feature_id | feature id | feat_vwap_1m |
| expr | expression | vwap(price, size) |
| window | window | 1m |
| owner | owner | team:alpha |
| version | version | 2.1.0 |
| ttl | online retention | 30d |
| inputs | upstream deps | ds://market/tick_rt |

Monitoring dimensions:

- online/offline parity.
- training/serving skew.
- label delay.

Drift thresholds (example):

| Metric | Threshold | Action |
| --- | --- | --- |
| PSI | > 0.2 | alert |
| KS | > 0.1 | replay comparison |
| parity_diff | > 1% | block publish |

Notes:

- Feature version binds to `schema.version` for reproducibility.
- Online backfills must record `feature_run_id`.
