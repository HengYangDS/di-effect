# 03 Metadata and Runbooks: Health Score

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-03.01 Data Map Health Score Template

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
- Thresholds for latency/freshness use GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md` baselines; release gates use GOV-04.07 in `docs/research/platform/governance/sections/04_release_acceptance.md`.
- Status bands are defined in the SSOT runbook and referenced by GOV-04.08 in `docs/research/platform/governance/sections/04_health_alerts.md`.
