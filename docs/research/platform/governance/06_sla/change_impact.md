# 06 SLA and Supplier Management: Change Impact

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-06.05 Change Impact Analysis Template

Change record fields:

| Field       | Meaning               |
| ----------- | --------------------- |
| dataset_id  | impacted dataset      |
| change_type | schema/logic/backfill |
| compat      | backward compatible?  |
| downstream  | impacted consumers    |
| test_plan   | regression plan       |
| rollback    | rollback path         |

Checklist:

- Does it affect L1/L2/L3 SLA?
- Does it affect PIT consistency and replay semantics?
- Do API contracts or rate limits change?
- Has canary and dual-write validation completed?

Notes:

- Incompatible changes must bump `schema.version` major.
- Update data map and audit events after completion.
