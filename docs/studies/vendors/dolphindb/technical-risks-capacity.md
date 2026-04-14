---
Status: stable
Date: 2026-04-14
---

# Implementation Delivery Readiness: Risks and Capacity

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


## DDB-06.01 Anti-Patterns and No-Go Zones

- Unpartitioned massive tables queried directly.
- Streaming and batch backfills sharing the same resource pool.
- Real-time paths without idempotency guarantees.
- Critical stream tables without HA.
- **Last Updated**: 2026-02-20

---

## DDB-06.02 Cost and Capacity Model (Simplified)

### DDB-06.02.01 Cost components

- Storage: raw + clean + feature layers.
- Compute: batch jobs + streaming + queries.
- Replication: DFS replica overhead.

### DDB-06.02.02 Capacity estimation

- Storage: daily increment * retention window.
- Compute: peak QPS and streaming throughput sizing.