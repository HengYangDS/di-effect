---
Status: stable
Date: 2026-04-14
---

# ML and Research Governance: Feature and Model Monitoring

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-03-27

## GOV-08.01 Feature Store and Model Monitoring Loop

Goal: maintain online/offline feature consistency and model stability.

Feature metadata:

| Field      | Meaning          | Example                         |
| ---------- | ---------------- | ------------------------------- |
| feature_id | feature id       | feat_vwap_1m                    |
| expr       | expression       | vwap(price, size)               |
| window     | window           | `policy.feature.window_default` |
| owner      | owner            | team:alpha                      |
| version    | version          | 2.1.0                           |
| ttl        | online retention | `policy.feature.ttl_default`    |
| inputs     | upstream deps    | ds://market/tick_rt             |

Monitoring dimensions:

- online/offline parity.
- training/serving skew.
- label delay.

Drift thresholds:

- PSI/KS thresholds and actions follow GOV-07.01 in
  [quality-quality-drift.md](./quality-quality-drift.md).
- parity_diff above `policy.feature.parity_diff_threshold_gold` blocks publish for gold features.

Notes:

- Feature version binds to `schema.version` for reproducibility.
- Online backfills must record `feature_run_id`.
- Resolve feature windows and parity thresholds via tier rules GOV-11.06 in
  [cost-tier-rules.md](./cost-tier-rules.md).