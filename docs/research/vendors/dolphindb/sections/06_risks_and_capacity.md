# 06 Implementation Delivery Readiness: Risks and Capacity

## 6.1 Anti-Patterns and No-Go Zones

- Unpartitioned massive tables queried directly.
- Streaming and batch backfills sharing the same resource pool.
- Real-time paths without idempotency guarantees.
- Critical stream tables without HA.

## 6.2 Cost and Capacity Model (Simplified)

### Cost components

- Storage: raw + clean + feature layers.
- Compute: batch jobs + streaming + queries.
- Replication: DFS replica overhead.

### Capacity estimation

- Storage: daily increment * retention window.
- Compute: peak QPS and streaming throughput sizing.
