# 03 Architecture and Models: Streaming Patterns

## 3.3 Streaming Compute Patterns

- Real-time aggregation: stream table -> time-series/session engine -> bar/metric streams.
- Cross-sectional factors: stream table -> cross-sectional engine -> factor snapshots.
- Real-time joins: market stream + reference table -> asof/window join -> normalized streams.
- Unified batch/stream: historical replay -> Reactive State Engine -> same outputs.
- CEP patterns: multi-event streams -> CEP rules -> signal outputs.
