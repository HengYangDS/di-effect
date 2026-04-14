---
Status: stable
Date: 2026-04-14
---

# Governance and Quality: Lifecycle and Tiers

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-04.01 Data Lifecycle and Storage Tiers

### DDB-04.01.01 Tiering strategy

- Hot: L1/L2 near-term window, low latency, resident in TSDB/OLAP.
- Warm: L2/L3 mid-term history for research and backtests.
- Cold: L3 long-term archives in object storage for audit and replay.

### DDB-04.01.02 Retention and archival

- Raw data retention is independent of features and factors.
- Partition-level backup and migration avoid full-database moves.
- Cold data managed via external object storage and plugin workflows.
- Retention governed by `lifecycle.retention_days` and `lifecycle.archive_uri`.
- PIT archive consistency checks required before archival.