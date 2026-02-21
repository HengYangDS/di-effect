# 07 Quality and Reliability: Reconciliation Pipeline

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-07.02 End-to-End Reconciliation Pipeline

Scope:

- raw vs clean vs feature vs serving.
- realtime vs replay (batch/stream parity).
- PIT vs base (semantic consistency).

Metrics:

- `row_count`, `checksum`, `sum/avg`, `quantile_diff`.

Checklist:

| Check          | Grain    | Threshold source                 |
| -------------- | -------- | -------------------------------- |
| row_count_diff | date+sym | SSOT 03_GOVERNANCE_COMPLIANCE.md |
| checksum_diff  | date     | SSOT 03_GOVERNANCE_COMPLIANCE.md |
| quantile_diff  | date+sym | SSOT 03_GOVERNANCE_COMPLIANCE.md |

Notes:

- Thresholds are defined in SSOT: `../../../../ssot/guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE.md`.
- Results write to `quality_report.json` and data map snapshots (per GOV-04.07 in `docs/research/platform/governance/sections/04_release_acceptance.md`).
- Failures go to quarantine and trigger replay.
- Use SSOT as the canonical reconciliation baseline; this table is an index.
