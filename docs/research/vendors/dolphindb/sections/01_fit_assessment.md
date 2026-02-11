# 01 Overview and Fit: Platform Fit

## DDB-01.08 Quant Data Platform Fit

### DDB-01.08.01 Strengths

- Time-series storage and queries: TSDB + partition pruning + asof/window joins.
- Real-time compute: streaming engines with Streaming SQL and CEP.
- Unified batch/stream: replay + Reactive State Engine.
- Multi-model expansion: VectorDB/TextDB/IMOLTP for specific workloads.

### DDB-01.08.02 Constraints and risks

- Low-latency engine requires licensing.
- Baseline compatibility changes require regression testing (see DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md`).
- Plugins and SDKs need coordinated binary upgrades.
- Ecosystem lock-in and integration cost must be assessed.

### DDB-01.08.03 Layer mapping

| Layer | Capabilities | Fit | Notes |
| --- | --- | --- | --- |
| L1 (target per DDB-07.05 in `docs/research/vendors/dolphindb/sections/07_poc_acceptance_metrics.md`) | Streaming engines + stream tables + TSDB | Conditional | Needs low-latency license, dedicated compute, strict watermarks |
| L2 (warm) | Streaming SQL + join engines + OLAP | High | Nearline enrichment aligned with GOV-06.07 (`docs/research/platform/governance/sections/06_sla_baselines.md`) |
| L3 (cold/PIT) | OLAP/TSDB + batch jobs | High | PIT alignment and archival aligned with GOV-06.07 (`docs/research/platform/governance/sections/06_sla_baselines.md`) |
