---
Status: stable
Date: 2026-04-14
---

# Quality and Reliability: Reconciliation Pipeline

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-07.02 End-to-End Reconciliation Pipeline

Scope:

- raw vs clean vs feature vs serving.
- realtime vs replay (batch/stream parity).
- PIT vs base (semantic consistency).

Metrics:

- `row_count`, `checksum`, `sum/avg`, `quantile_diff`.

Checklist:

| Check          | Grain    | Threshold source              |
| -------------- | -------- | ----------------------------- |
| row_count_diff | date+sym | SSOT governance-compliance.md |
| checksum_diff  | date     | SSOT governance-compliance.md |
| quantile_diff  | date+sym | SSOT governance-compliance.md |

Notes:

- Thresholds are defined in SSOT:
  [`docs/guides/data-platform/operations/governance-and-compliance.md`][ref-1].
- Results write to `quality_report.json` and data map snapshots (per GOV-04.07 in
  [`release-release-acceptance.md`](release-release-acceptance.md)).
- Failures go to quarantine and trigger replay.
- Use SSOT as the canonical reconciliation baseline; this table is an index.

[ref-1]: ../../../guides/data-platform/operations/governance-and-compliance.md
