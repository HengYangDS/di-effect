---
Status: stable
Date: 2026-04-14
---

# Ops Productization: SLI and SLO Templates

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-10.06 SLI/SLO Templates

- SLI: P99 stream latency, P95 query latency, ingest throughput.
- SLO: L1 P99 per DDB-07.05 in
  [`poc-planning-acceptance-metrics.md`](poc-planning-acceptance-metrics.md); L2/L3 per governance
  baselines (GOV-06.07 in [`../../platform/governance/sla-sla-baselines.md`][ref-1]).
- SLA: availability and traceability per SLA contracts and baselines.

### DDB-10.06.01 Dataset tier and SLA matrix

| Tier   | Use case       | L1 E2E P99                                                                                                | L2/L3 baselines                                                                                                                                   | Notes           |
| ------ | -------------- | --------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- | --------------- |
| Gold   | trading/risk   | L1 baseline (per DDB-07.05 in [`poc-planning-acceptance-metrics.md`](poc-planning-acceptance-metrics.md)) | L2 baseline and L3 baseline (per GOV-06.07 in [`../../platform/governance/sla-sla-baselines.md`](../../platform/governance/sla-sla-baselines.md)) | critical        |
| Silver | studies/mining | relaxed vs L1 baseline                                                                                    | relaxed vs GOV-06.07 in [`../../platform/governance/sla-sla-baselines.md`](../../platform/governance/sla-sla-baselines.md) for L2 and L3          | tolerable delay |
| Bronze | experiments    | best-effort                                                                                               | best-effort for L2 and L3                                                                                                                         | low priority    |

Notes:

- SLA defaults to `catalog.tier` and can be overridden per dataset.
- L1 acceptance targets anchor per DDB-07.05 in
  [`poc-planning-acceptance-metrics.md`](poc-planning-acceptance-metrics.md); L2/L3 baselines anchor
  per GOV-06.07 in [`../../platform/governance/sla-sla-baselines.md`][ref-2].
- Overrides require audit and rollback plans.

[ref-1]: ../../platform/governance/sla-sla-baselines.md
[ref-2]: ../../platform/governance/sla-sla-baselines.md
