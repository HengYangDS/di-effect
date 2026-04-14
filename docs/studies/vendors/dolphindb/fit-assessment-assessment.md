---
Status: stable
Date: 2026-04-14
---

# Overview and Fit: Platform Fit

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-03-27

## DDB-01.08 Quant Data Platform Fit

### DDB-01.08.01 Strengths

- Time-series storage and queries: TSDB + partition pruning + asof/window joins.
- Real-time compute: streaming engines with Streaming SQL and CEP.
- Unified batch/stream: replay + Reactive State Engine.
- Multi-model expansion: VectorDB/TextDB/IMOLTP for specific workloads.

### DDB-01.08.02 Constraints and risks

- Low-latency engine requires licensing.
- Baseline compatibility changes require regression testing (per DDB-01.09 in
  [fit-assessment-version-facts.md](./fit-assessment-version-facts.md)).
- Plugins and SDKs need coordinated binary upgrades and strict version alignment.
- Python 3.6 and 3.7 are dropped in the latest Python API notes; update runtime baselines early.
- Grafana front-end plugin is not maintained; prefer the backend plugin per DDB-03.09 in
  [integration-ecosystem.md](./integration-ecosystem.md).
- Ecosystem lock-in and integration cost must be assessed.

### DDB-01.08.03 Layer mapping

| Layer                                                                                                   | Capabilities                             | Fit         | Notes                                                                                                                                                 |
| ------------------------------------------------------------------------------------------------------- | ---------------------------------------- | ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------- |
| L1 (target per DDB-07.05 in [poc-planning-acceptance-metrics.md](./poc-planning-acceptance-metrics.md)) | Streaming engines + stream tables + TSDB | Conditional | Needs low-latency license, dedicated compute, strict watermarks                                                                                       |
| L2 (warm)                                                                                               | Streaming SQL + join engines + OLAP      | High        | Nearline enrichment aligned with GOV-06.07 in [../../platform/governance/sla-sla-baselines.md](../../platform/governance/sla-sla-baselines.md)        |
| L3 (cold/PIT)                                                                                           | OLAP/TSDB + batch jobs                   | High        | PIT alignment and archival aligned with GOV-06.07 in [../../platform/governance/sla-sla-baselines.md](../../platform/governance/sla-sla-baselines.md) |