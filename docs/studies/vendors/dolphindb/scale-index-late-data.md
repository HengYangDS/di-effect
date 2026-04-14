---
Status: stable
Date: 2026-04-14
---

# Scale and SLA: Index and Late Data

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


## DDB-14.10 TSDB/OLAP Index and Sort Strategy

- TSDB: high ingest + time-series queries; prefer `sym+ts` sortKey.
- OLAP: wide analytics and batch aggregation; avoid frequent small writes.
- Queries must include partition keys for pruning.
- Avoid high-cardinality sort keys that hurt ingest.
- **Last Updated**: 2026-02-20

---

## DDB-14.11 Late/Out-of-Order Data Handling

- Use `acceptedDelay` and window parameters for short disorder.
- Route beyond-window records into patch paths.
- Watermark is a temporary buffer, not a steady-state tool.