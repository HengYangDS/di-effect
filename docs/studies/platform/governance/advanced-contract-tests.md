---
Status: stable
Date: 2026-04-14
---

# Cross-Region and Lifecycle: Contract Tests

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-10.08 Contract Test Suite and CI Gates

Goal: verify contracts, quality, and compatibility before release.

Test scope:

| Type     | Content                  | Output                |
| -------- | ------------------------ | --------------------- |
| schema   | field diff/compatibility | `schema_diff.json`    |
| quality  | row/null/uniqueness      | `quality_report.json` |
| sla      | freshness/latency        | `sla_metrics.csv`     |
| contract | API/field contract       | `contract_check.md`   |

Gate rules:

- `schema.version` change must pass compatibility checks.
- Gold dataset quality failure blocks release.
- SLA evidence must include peak trading windows.

Notes:

- Test suite aligns with runbook thresholds.
- Results update data map version history.
- Evidence artifacts align with the GOV-04.07 in
  [`release-release-acceptance.md`](release-release-acceptance.md) acceptance deliverables.