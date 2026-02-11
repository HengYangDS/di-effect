# 10 Cross-Region and Lifecycle: Change Controls

## 10.6 Change Freeze Windows

| Window | Description | Allowed changes |
| --- | --- | --- |
| pre-market | 30m before open | emergency fixes only |
| trading hours | during session | no production changes |
| post-market | 30m after close | standard releases |
| weekends | non-trading | major upgrades |

Emergency changes:

- Require `incident_id` and rollback window.
- Limited to L1 hot path fixes.

## 10.7 Critical Dependency List and Drills

Dependency fields:

| Field | Meaning |
| --- | --- |
| dataset_id | critical dataset |
| upstream | upstream deps |
| downstream | key consumers |
| tier | gold/silver/bronze |
| rto/rpo | recovery targets |

Drills:

- Quarterly dependency failure drills.
- Results recorded in runbooks and audit.

Notes:

- Critical paths default to gold datasets.
- Dependency changes update data map lineage.

## 10.8 Contract Test Suite and CI Gates

Goal: verify contracts, quality, and compatibility before release.

Test scope:

| Type | Content | Output |
| --- | --- | --- |
| schema | field diff/compatibility | `schema_diff.json` |
| quality | row/null/uniqueness | `quality_report.json` |
| sla | freshness/latency | `sla_metrics.csv` |
| contract | API/field contract | `contract_check.md` |

Gate rules:

- `schema.version` change must pass compatibility checks.
- Gold dataset quality failure blocks release.
- SLA evidence must include peak trading windows.

Notes:

- Test suite aligns with runbook thresholds.
- Results update data map version history.
- Evidence artifacts align with the 4.7 acceptance deliverables.
