---
Status: stable
Date: 2026-04-14
---

# POC and Strategy: Full-Potential Strategy (Engine Matching)

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-02.04 Scenario Layers and Engine Matching

- Market data time series: TSDB + composite partitioning (date + symbol).
- Cross-sectional factors: OLAP + Cross-Sectional Engine.
- Real-time factors and signals: Reactive State Engine + Streaming SQL.
- Event-driven strategies: CEP + Streaming SQL.
- Low-latency OLTP-like workloads: IMOLTP or PKEY (based on update patterns).
- Research and search: VectorDB/TextDB for vector or text analytics.