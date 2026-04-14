---
Status: stable
Date: 2026-04-14
---

# Architecture and Models: Decision Matrices

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-03.08 Decision Matrices

### DDB-03.08.01 Engine selection

| Data domain           | Characteristics                     | Recommended engine | Rationale                          |
| --------------------- | ----------------------------------- | ------------------ | ---------------------------------- |
| Tick/trade/order flow | high throughput, strong time series | TSDB               | optimized time-series writes/reads |
| Bars/aggregates       | medium frequency, wide tables       | TSDB/OLAP          | balanced query and aggregation     |
| Reference data        | frequent updates                    | PKEY               | fast updates and key lookups       |
| Low-latency state     | low latency, strong consistency     | IMOLTP             | in-memory OLTP                     |
| Vector search         | embeddings                          | VectorDB           | similarity search                  |
| Text analytics        | events/news                         | TextDB             | full-text query and analysis       |

### DDB-03.08.02 Partitioning strategy

| Table type                 | Partition keys | Recommendation                  |
| -------------------------- | -------------- | ------------------------------- |
| High-frequency time series | date + sym     | VALUE/RANGE (date) + HASH (sym) |
| Aggregate tables           | date + sym     | VALUE (date) + HASH (sym)       |
| Dimension tables           | sym            | HASH (sym)                      |
| Portfolio/account          | date + account | VALUE (date) + HASH (account)   |

### DDB-03.08.03 Streaming engine mapping

| Goal                         | Engine                   | Trigger            |
| ---------------------------- | ------------------------ | ------------------ |
| Fixed-window aggregation     | Time-Series Engine       | fixed windows      |
| Trading-session windows      | Daily Time-Series Engine | trading sessions   |
| Dynamic session windows      | Session Window Engine    | inactivity gaps    |
| Latest snapshot factors      | Cross-Sectional Engine   | latest records     |
| Unified batch/stream factors | Reactive State Engine    | shared batch logic |
| Anomaly detection            | Anomaly Detection Engine | rules/metrics      |