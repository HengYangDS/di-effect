# 12 Ops Tooling: Partition and Index Tuning

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-12.07 Partition and Index Tuning

- Core tables include `date` and `sym` partition keys.
- Hash bucket count scales with data nodes.
- For TSDB, tune `sortKey` for query patterns.
