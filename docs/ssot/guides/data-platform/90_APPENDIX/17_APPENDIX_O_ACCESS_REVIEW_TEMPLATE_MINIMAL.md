# Appendix O: Access Review Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../90_APPENDIX.md](../90_APPENDIX.md)

> **Goal**: Provide a compact, repeatable access review record.

Required fields:

| Field            | Type | Notes                 |
| ---------------- | ---- | --------------------- |
| `review_id`      | str  | unique id             |
| `window.start`   | date | review start date     |
| `window.end`     | date | review end date       |
| `reviewers`      | list | owner + governance    |
| `datasets`       | list | dataset ids in scope  |
| `roles`          | list | roles reviewed        |
| `exceptions`     | list | time-bound grants     |
| `decision`       | str  | approve/modify/revoke |
| `follow_up`      | list | remediation actions   |
| `next_review_at` | date | schedule              |

Minimal record example:

```json
{
  "review_id": "access_rev_2026_01",
  "window": {"start": "2026-01-01", "end": "2026-01-31"},
  "reviewers": ["owner:team_data", "role:governance"],
  "datasets": ["ds://orders_gold", "ds://inventory_silver"],
  "roles": ["role:analyst", "role:platform"],
  "exceptions": [{"principal": "user:alice", "expires_at": "2026-02-15"}],
  "decision": "approve_with_changes",
  "follow_up": ["remove expired grants", "update owner tags"],
  "next_review_at": "2026-04-30"
}
```

Notes:

- Store review records in the audit sink.
- Keep the review scope dataset-centric; no script content required.

---
