# 01 Overview and Fit: Platform Fit

## 1.8 Quant Data Platform Fit

### 1.8.1 Strengths

- Time-series storage and queries: TSDB + partition pruning + asof/window joins.
- Real-time compute: streaming engines with Streaming SQL and CEP.
- Unified batch/stream: replay + Reactive State Engine.
- Multi-model expansion: VectorDB/TextDB/IMOLTP for specific workloads.

### 1.8.2 Constraints and risks

- Low-latency engine requires licensing.
- Baseline compatibility changes require regression testing (see 1.9).
- Plugins and SDKs need coordinated binary upgrades.
- Ecosystem lock-in and integration cost must be assessed.

### 1.8.3 Layer mapping

| Layer | Capabilities | Fit | Notes |
| --- | --- | --- | --- |
| L1 (target per 7.5) | Streaming engines + stream tables + TSDB | Conditional | Needs low-latency license, dedicated compute, strict watermarks |
| L2 (warm) | Streaming SQL + join engines + OLAP | High | Nearline enrichment aligned with governance 6.7 |
| L3 (cold/PIT) | OLAP/TSDB + batch jobs | High | PIT alignment and archival aligned with governance 6.7 |
