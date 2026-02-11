# 07 Quality and Reliability: Reconciliation Pipeline

## 7.2 End-to-End Reconciliation Pipeline

Scope:

- raw vs clean vs feature vs serving.
- realtime vs replay (batch/stream parity).
- PIT vs base (semantic consistency).

Metrics:

- `row_count`, `checksum`, `sum/avg`, `quantile_diff`.

Checklist:

| Check | Grain | Pass threshold |
| --- | --- | --- |
| row_count_diff | date+sym | <= 0.1% |
| checksum_diff | date | 0 |
| quantile_diff | date+sym | <= 0.5% |

Notes:

- Results write to `quality_report.json` and data map snapshots (see 4.7).
- Failures go to quarantine and trigger replay.
