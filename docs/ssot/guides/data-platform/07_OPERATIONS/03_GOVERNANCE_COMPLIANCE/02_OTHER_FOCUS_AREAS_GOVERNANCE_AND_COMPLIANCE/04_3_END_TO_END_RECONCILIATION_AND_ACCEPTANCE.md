# 3. End-to-End Reconciliation and Acceptance

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Confirm data correctness after changes or recovery.

| Check       | Signal             | Tool            | Pass criteria    |
| ----------- | ------------------ | --------------- | ---------------- |
| Row count   | `data.volume.rows` | hooks + audit   | within bounds    |
| Checksums   | hash comparison    | snapshot diff   | match for window |
| As-of joins | PIT join counts    | query           | expected range   |
| Quality     | `quality.pass`     | quality adapter | true             |

Notes:

- Use the same `backfill.window` when reconciling.
- Record acceptance in audit logs.

Reconciliation strategy (minimal):

| Step    | Method                | Output          |
| ------- | --------------------- | --------------- |
| Profile | count + min/max       | baseline stats  |
| Hash    | checksum by partition | drift signal    |
| Join    | PIT as-of join        | integrity check |
| Diff    | sample + full         | report          |

Tolerance policy:

- `obs.volume.min/max` defines allowable row count delta.
- Checksum mismatch triggers a replay for the same window.
- Sample diff > threshold requires full diff.
