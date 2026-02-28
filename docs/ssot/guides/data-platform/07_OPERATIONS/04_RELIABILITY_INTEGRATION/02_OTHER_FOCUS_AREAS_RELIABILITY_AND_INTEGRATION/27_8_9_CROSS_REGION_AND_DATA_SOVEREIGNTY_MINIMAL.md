# 8.9 Cross-Region and Data Sovereignty (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Meet data sovereignty and HA needs without violating compliance.

| Scenario        | Pattern                            | Evidence                                         |
| --------------- | ---------------------------------- | ------------------------------------------------ |
| Low-latency     | cross-region subscribe (read-only) | `replication.log`                                |
| Historical sync | batch export/import                | `export_event`                                   |
| Restricted data | masked views only                  | `governance.classification`, `governance.region` |

Notes:

- `governance.classification` + `governance.region` tags drive allowed sync.
- Failover promotion must be approved and audited.
