# 03 Metadata and Runbooks: Health Score

## 3.1 Data Map Health Score Template

Health score definition is canonical in SSOT:
`../../../../ssot/guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md` (Dataset Health Score).

Inputs (minimum):

- e2e_latency_p99
- freshness_s
- patch_backlog_rows
- quality_pass
- pit_gap_count

Notes:

- Scores are for visualization and routing only.
- L2/L3 can reduce latency weights and raise quality/cost weights with approval.
- Thresholds for latency/freshness use 6.7 baselines; release gates use 4.7.
- Status bands are defined in the SSOT runbook and referenced by 4.8.
