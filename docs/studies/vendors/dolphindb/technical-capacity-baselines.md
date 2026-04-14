---
Status: stable
Date: 2026-04-14
---

# Governance and Quality: Capacity Baselines

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-04.03 Capacity Planning and Performance Baselines

- Estimate 12-24 month growth from daily increments.
- Partition design focuses on query pruning.
- Model peak streaming throughput and batch query concurrency separately.
- Baselines: ingest rows/s and MB/s, query P50/P95/P99, end-to-end lag, concurrency mix.