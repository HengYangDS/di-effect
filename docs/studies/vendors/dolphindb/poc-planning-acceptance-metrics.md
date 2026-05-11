---
Status: stable
Date: 2026-04-14
---

# Core Templates: POC Acceptance Metrics

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-03-27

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

- Baselines follow the hot path SLA runbook
  ([docs/guides/data-platform/operations/hot-path-sla-5s.md][ref-1]) and `policy.sla.l1.baseline_s`.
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

- Quality gate defaults live in
  [docs/guides/data-platform/appendix.md](../../../guides/data-platform/appendix.md).
- Reconciliation and lineage thresholds live in
  [docs/guides/data-platform/operations/governance-and-compliance.md][ref-2].

### DDB-07.05.04 Availability and recovery

| Metric           | Target                          | Notes                     |
| ---------------- | ------------------------------- | ------------------------- |
| Availability     | `policy.sla.availability_pct`   | trading hours             |
| HA failover      | SSOT incident and drill targets | controller + stream table |
| Backfill runtime | SSOT backfill window            | typical patch window      |

Notes:

- Incident targets follow [docs/guides/data-platform/operations/incident-template.md][ref-3] and
  [docs/guides/data-platform/operations/hot-path-sla-5s.md][ref-4].

### DDB-07.05.05 Deliverables

- SLA dashboards + raw monitoring exports.
- Patch/backfill logs and reconciliation reports.
- Data map snapshot (health fields).
- Isolation and concurrency test report.
- Evidence pack artifacts follow DDB-09.01 in
  [poc-planning-evidence-pack.md](./poc-planning-evidence-pack.md).

[ref-1]: ../../../guides/data-platform/operations/hot-path-sla-5s.md
[ref-2]: ../../../guides/data-platform/operations/governance-and-compliance.md
[ref-3]: ../../../guides/data-platform/operations/incident-template.md
[ref-4]: ../../../guides/data-platform/operations/hot-path-sla-5s.md
