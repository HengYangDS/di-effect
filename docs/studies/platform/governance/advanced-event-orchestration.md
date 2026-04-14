---
Status: stable
Date: 2026-04-14
---

# ML and Research Governance: Event-Driven Orchestration

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-08.04 Event-Driven Governance Orchestration

Goal: automate governance actions with events.

Event types:

- `quality_fail`, `sla_breach`, `schema_change`, `backfill_done`.
- `access_grant`, `access_revoke`, `data_export`.

Rule examples:

| Event         | Condition    | Action                    |
| ------------- | ------------ | ------------------------- |
| quality_fail  | Gold dataset | block publish + notify    |
| sla_breach    | P0           | degrade + replay          |
| schema_change | major        | freeze publish + rollback |

Action template (JSON):

```json
{
  "event_type": "quality_fail",
  "dataset_id": "ds://market/minute_rt",
  "action": ["block_publish", "notify:oncall", "start_backfill"],
  "runbook_id": "rbk_l1_hotpath_001",
  "ts": "YYYY-MM-DDTHH:MM:SSZ"
}
```

Notes:

- Rules must align with gates, runbooks, and SLA definitions.
- Automated actions require audit trails and rollback paths.