# 03 Metadata and Runbooks: Health and Runbooks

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

## 3.2 L1/L2/L3 Runbook Template

| Tier | Trigger | Action | Rollback/Degrade | Owner |
| --- | --- | --- | --- | --- |
| L1 | e2e P99 > L1 baseline (see 6.7) | isolate resources + watermark tune | degrade to minute-only | platform/data |
| L1 | patch backlog > threshold | pause publish + backfill | rollback to prior version | data |
| L2 | delay > L2 baseline (see 6.7) | expand queue + limit concurrency | degrade to L3 baseline window (see 6.7) | platform |
| L3 | delay > L3 baseline (see 6.7) | rerun failed jobs | degrade to snapshot | data |

Notes:

- L1 response must stabilize within 5 minutes.
- L2/L3 allow manual intervention but require audit records.

## 3.3 Replay/Degrade/Rollback Drill Checklist

| Drill | Frequency | Goal | Acceptance |
| --- | --- | --- | --- |
| L1 hot path replay | monthly | stable patch mechanism | PIT gap = 0 |
| Schema rollback | quarterly | rollback is executable | recovery <= 10 min |
| Access revoke | monthly | audit and revoke | revoke <= 5 min |
| Hot/cold migration | semi-annual | cost control | no query degradation |

Notes:

- Drill outputs enter runbook records.
- Include both peak and off-peak sessions.
