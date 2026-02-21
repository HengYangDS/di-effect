# 08 ML and Research Governance: Backtest Traceability

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-08.02 Backtest Traceability and Experiment Management

Goal: make research results reproducible, auditable, and rollback-safe.

Experiment metadata:

| Field           | Meaning         | Example            |
| --------------- | --------------- | ------------------ |
| experiment_id   | experiment id   | exp_YYYYMMDD_001   |
| dataset_version | data version    | minute_rt_v1@1.0.0 |
| feature_version | feature set     | feat_set_v3        |
| code_commit     | code version    | git:abcd123        |
| as_of_time      | backtest anchor | YYYY-MM-DD HH:MM   |
| result_uri      | result location | oss://exp/exp_001  |

Deliverables:

- `metrics.json` (returns/drawdown/win rate).
- `positions.parquet`.
- `signals.parquet`.
- `data_lineage.json`.

Notes:

- Bind results to `schema.version` and `as_of_time`.
- High-impact strategies require reproducible experiments.
