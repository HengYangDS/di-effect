# 07 Core Templates: POC Acceptance Metrics

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-07.05 POC Acceptance Template (Quantified Metrics)

### DDB-07.05.01 Performance and latency

| Metric                       | Target                          | Notes                       |
| ---------------------------- | ------------------------------- | --------------------------- |
| Tick/snapshot/minute E2E P99 | hot path SLA baseline           | event_time to publish       |
| Tick/snapshot/minute E2E P95 | hot path P95 guidance           | core trading hours          |
| Minute publish_delay P99     | hot path publish-delay baseline | minute_end to publish       |
| Patch backlog                | backlog limit baseline          | aligned with tier threshold |
| Watermark lag P99            | watermark lag baseline          | default watermark           |

Notes:

- Baselines follow the hot path SLA runbook (`docs/ssot/guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md`) and `policy.sla.l1.baseline_s`.
- Backlog and watermark limits also follow the hot path SLA runbook.

### DDB-07.05.02 Throughput and mixed workload

| Metric                     | Target              | Notes                     |
| -------------------------- | ------------------- | ------------------------- |
| Tick ingest throughput     | peak target         | baseline to business peak |
| Snapshot ingest throughput | peak target         | same baseline             |
| Research concurrency       | no impact on L1 P99 | isolation proof           |

### DDB-07.05.03 Correctness and governance

| Metric                  | Target                                | Notes                 |
| ----------------------- | ------------------------------------- | --------------------- |
| PIT reconciliation diff | SSOT reconciliation thresholds        | sampled windows       |
| quality.pass            | SSOT quality gates                    | critical checks       |
| lineage coverage        | SSOT governance compliance thresholds | gold data             |
| audit events            | complete                              | runtime/degrade/patch |

Notes:

- Quality gate defaults live in `docs/ssot/guides/data-platform/90_APPENDIX.md`.
- Reconciliation and lineage thresholds live in `docs/ssot/guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE.md`.

### DDB-07.05.04 Availability and recovery

| Metric           | Target                          | Notes                     |
| ---------------- | ------------------------------- | ------------------------- |
| Availability     | `policy.sla.availability_pct`   | trading hours             |
| HA failover      | SSOT incident and drill targets | controller + stream table |
| Backfill runtime | SSOT backfill window            | typical patch window      |

Notes:

- Incident targets follow `docs/ssot/guides/data-platform/07_OPERATIONS/06_INCIDENT_TEMPLATE.md` and `docs/ssot/guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md`.

### DDB-07.05.05 Deliverables

- SLA dashboards + raw monitoring exports.
- Patch/backfill logs and reconciliation reports.
- Data map snapshot (health fields).
- Isolation and concurrency test report.
- Evidence pack artifacts follow DDB-09.01 in `docs/research/vendors/dolphindb/sections/09_evidence_pack.md`.
