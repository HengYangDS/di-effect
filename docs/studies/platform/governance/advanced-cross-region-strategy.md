---
Status: stable
Date: 2026-04-14
---

# Cross-Region and Lifecycle: Strategy

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-10.01 Cross-Cluster and Data Sovereignty Strategy

Goal: meet sovereignty and multi-region availability needs.

- Single writer, multi-reader: primary writes, regional clusters subscribe read-only.
- Asynchronous replication for critical tables to avoid dual-write conflicts.
- Region isolation: sensitive data must not cross borders.
- DR promotion: read-only becomes write only during failover.

Sync modes (example):

| Scenario             | Method                     | Notes              |
| -------------------- | -------------------------- | ------------------ |
| Low latency          | cross-cluster subscription | stream consistency |
| Historical sync      | batch export/import        | nightly window     |
| Compliance isolation | masked sync                | view-layer output  |

Notes:

- Sovereignty driven by `governance.classification` and `governance.region`.
- Cross-region sync logs `export_event` and `replication_log`.