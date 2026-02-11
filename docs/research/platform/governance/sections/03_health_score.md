# 03 Metadata and Runbooks: Health Score

## 3.1 Data Map Health Score Template

L1 core indicator weights:

| Metric | Weight | Scoring |
| --- | --- | --- |
| e2e_latency_p99 | 0.35 | proportional penalty above threshold |
| freshness_s | 0.25 | proportional penalty above threshold |
| patch_backlog_rows | 0.15 | proportional penalty above threshold |
| quality_pass | 0.15 | fail deducts 30 |
| pit_gap_count | 0.10 | >0 deducts 20 |

Example formula:

- `score = 100 - sum(weight_i * penalty_i)`.
- `status`: `green >= 90`, `yellow >= 75`, `red < 75`.

Notes:

- Scores are for visualization and routing only.
- L2/L3 can reduce latency weights and raise quality/cost weights.
- Thresholds for latency/freshness use 6.7 baselines; release gates use 4.7.
