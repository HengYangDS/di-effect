# 2.1 Contract Test Suite and CI Gate (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Validate schema, quality, and SLA before promotion.

Key takeaways:

- CI gates run on every contract change.
- Gold datasets fail fast on quality or SLA breaches.
- Evidence is stored alongside the data map snapshot.

| Test     | Scope                  | Output                | Gate                     |
| -------- | ---------------------- | --------------------- | ------------------------ |
| Schema   | compatibility + diff   | `schema_diff.json`    | block breaking changes   |
| Quality  | row/null/unique checks | `quality_report.json` | block on failure         |
| SLA      | freshness + latency    | `sla_metrics.csv`     | block on hot-path breach |
| Contract | API + field contract   | `contract_check.md`   | warn or block by tier    |

Notes:

- Bind results to `release.version` and `schema.version`.
- Store artifacts in the audit sink for traceability.
