---
Status: stable
Date: 2026-04-14
---

# Metadata and Runbooks: Health Score

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-03-27

## GOV-03.01 Data Map Health Score Template

Health score definition is canonical in SSOT:
[hot-path-sla-5s.md](../../../guides/data-platform/operations/hot-path-sla-5s.md) (Dataset Health
Score).

Inputs (minimum):

- e2e_latency_p99
- freshness_s
- patch_backlog_rows
- quality_pass
- pit_gap_count

Notes:

- Scores are for visualization and routing only.
- L2/L3 can reduce latency weights and raise quality/cost weights with approval.
- Thresholds for latency/freshness use GOV-06.07 in
  [sla-sla-baselines.md](./sla-sla-baselines.md) baselines; release gates use GOV-04.07 in
  [release-release-acceptance.md](./release-release-acceptance.md).
- Status bands are defined in the SSOT runbook and referenced by GOV-04.08 in
  [operations-health-alerts.md](./operations-health-alerts.md).