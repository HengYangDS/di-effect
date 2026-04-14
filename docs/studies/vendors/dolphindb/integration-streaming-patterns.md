---
Status: stable
Date: 2026-04-14
---

# Architecture and Models: Streaming Patterns

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-03.03 Streaming Compute Patterns

- Real-time aggregation: stream table to time-series/session engine to bar/metric streams.
- Cross-sectional factors: stream table to cross-sectional engine to factor snapshots.
- Real-time joins: market stream + reference table to asof/window join to normalized streams.
- Unified batch/stream: historical replay to Reactive State Engine to same outputs.
- CEP patterns: multi-event streams to CEP rules to signal outputs.