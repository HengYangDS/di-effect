---
Status: stable
Date: 2026-04-14
---

# Ops Tooling: Partition and Index Tuning

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-12.07 Partition and Index Tuning

- Core tables include `date` and `sym` partition keys.
- Hash bucket count scales with data nodes.
- For TSDB, tune `sortKey` for query patterns.