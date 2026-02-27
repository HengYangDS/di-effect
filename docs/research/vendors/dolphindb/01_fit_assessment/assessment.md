# 01 Overview and Fit: Platform Fit

- **Last Updated**: 2026-02-20

## DDB-01.08 Quant Data Platform Fit

### DDB-01.08.01 Strengths

- Time-series storage and queries: TSDB + partition pruning + asof/window joins.
- Real-time compute: streaming engines with Streaming SQL and CEP.
- Unified batch/stream: replay + Reactive State Engine.
- Multi-model expansion: VectorDB/TextDB/IMOLTP for specific workloads.

### DDB-01.08.02 Constraints and risks

- Low-latency engine requires licensing.
- Baseline compatibility changes require regression testing (per DDB-01.09 in `version_facts.md`).
- Plugins and SDKs need coordinated binary upgrades and strict version alignment.
- Python 3.6 and 3.7 are dropped in the latest Python API notes; update runtime baselines early.
- Grafana front-end plugin is not maintained; prefer the backend plugin per DDB-03.09 in
  `../03_integration/ecosystem.md`.
- Ecosystem lock-in and integration cost must be assessed.

### DDB-01.08.03 Layer mapping

| Layer                                                                                                | Capabilities                             | Fit         | Notes                                                                                                       |
| ---------------------------------------------------------------------------------------------------- | ---------------------------------------- | ----------- | ----------------------------------------------------------------------------------------------------------- |
| L1 (target per DDB-07.05 in `../02_poc_planning/acceptance_metrics.md`) | Streaming engines + stream tables + TSDB | Conditional | Needs low-latency license, dedicated compute, strict watermarks                                             |
| L2 (warm)                                                                                            | Streaming SQL + join engines + OLAP      | High        | Nearline enrichment aligned with GOV-06.07 in `../../../platform/governance/06_sla/sla_baselines.md`        |
| L3 (cold/PIT)                                                                                        | OLAP/TSDB + batch jobs                   | High        | PIT alignment and archival aligned with GOV-06.07 in `../../../platform/governance/06_sla/sla_baselines.md` |
