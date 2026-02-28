# 3.2 Reconciliation Pipeline (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Validate consistency across raw, clean, feature, and serving layers.

Scope (minimum):

- raw vs clean vs feature vs serving
- realtime vs replay (batch/stream parity)
- PIT vs base (as-of correctness)

Checks (example):

| Check            | Granularity | Pass threshold |
| ---------------- | ----------- | -------------- |
| `row_count_diff` | date+sym    | \<= 0.1%       |
| `checksum_diff`  | date        | 0              |
| `quantile_diff`  | date+sym    | \<= 0.5%       |

Notes:

- Write results to `quality_report.json` and data map snapshots.
- Failures route to replay + quarantine.

Report template (fields):

- `window`, `partition.key`, `partition.value`
- `row_count`, `row_delta_pct`
- `checksum_match`, `sample_mismatch_pct`
- `quality.pass`, `lineage.emitted`

Notes:

- Store reports in audit sink and catalog metadata.
- Use the same `release.version` as the recovery run.
