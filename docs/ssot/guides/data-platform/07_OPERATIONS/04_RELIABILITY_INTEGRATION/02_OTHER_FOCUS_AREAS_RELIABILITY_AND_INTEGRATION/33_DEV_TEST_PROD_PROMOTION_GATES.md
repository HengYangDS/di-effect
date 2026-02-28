# 13. Dev/Test/Prod Promotion Gates

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Provide a clear release path with rollback guards.

| Stage | Entry criteria    | Required checks                    | Blockers          |
| ----- | ----------------- | ---------------------------------- | ----------------- |
| Dev   | policy lint       | unit tests                         | schema errors     |
| Test  | replay window     | checksum + quality + impact report | drift > threshold |
| Prod  | approval + canary | SLA + lineage + impact report      | audit missing     |

Notes:

- Use `release.version` and the script registry hash (`script.hash`) for promotion.
- If `quality.pass=false`, block promotion.
- Lineage gate assumes `lineage.emit=true` in metadata.
- Impact report uses Impact Analysis Report Template template and must be stored in the audit sink.
