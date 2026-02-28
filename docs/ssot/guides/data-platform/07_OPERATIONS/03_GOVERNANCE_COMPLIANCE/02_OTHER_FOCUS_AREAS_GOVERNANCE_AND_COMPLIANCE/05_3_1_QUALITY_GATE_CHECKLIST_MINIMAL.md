# 3.1 Quality Gate Checklist (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Standardize quality checks before promotion.

| Check          | Purpose                   | Failure action    |
| -------------- | ------------------------- | ----------------- |
| schema/version | enforce schema match      | block release     |
| row_count      | detect volume drift       | quarantine window |
| null_ratio     | guard critical fields     | warn or block     |
| key_uniqueness | enforce PK integrity      | block release     |
| time_order     | enforce time monotonicity | replay window     |
| pit_gap        | detect PIT gaps           | freeze + backfill |

Notes:

- Gold datasets default to strict mode; Silver/Bronze may warn.
- Sync results to the data map health snapshot.
