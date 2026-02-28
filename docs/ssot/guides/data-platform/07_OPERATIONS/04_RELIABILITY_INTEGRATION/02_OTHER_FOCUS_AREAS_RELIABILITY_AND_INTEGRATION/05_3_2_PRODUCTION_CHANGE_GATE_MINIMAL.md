# 3.2 Production Change Gate (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Provide a unified gate template for production changes.

Key takeaways:

- Use the same gate for pipeline changes and new dataset releases.
- Store gate evidence in the audit sink.
- Keep gate thresholds aligned with the hot path SLA runbook.

| Gate           | Minimum requirement                | Audit fields                             |
| -------------- | ---------------------------------- | ---------------------------------------- |
| Change request | impact assessment + replay window  | `release.version`, `ownership.team`      |
| Canary         | 5-10% traffic or 1-2 trading days  | `canary.percent`, `canary.window`        |
| Gate pass      | `quality.pass=true` + SLA met      | `obs.freshness_sla_s`, `quality.profile` |
| Rollback       | trigger condition + target version | `rollback.trigger`, `rollback.target`    |

Notes:

- High-impact changes must attach lineage diff and impact radius.
- Keep gate policy consistent with the hot path runbook.

#### Change Impact Analysis (Minimal)

> **Goal**: Make change radius explicit before promotion.

Minimum fields:

| Field           | Description                     |
| --------------- | ------------------------------- |
| `dataset_id`    | primary change target           |
| `impact_radius` | downstream datasets + consumers |
| `lineage.diff`  | before/after lineage snapshot   |
| `sla_impact`    | expected SLA change             |
| `rollback_plan` | fallback version or recovery    |
| `owner`         | accountable team                |

Notes:

- Derive the downstream list from the data map.
- Store the report id in the audit sink.

#### Release Freeze and Change Window (Minimal)

> **Goal**: Prevent high-risk releases during sensitive windows.

| Window    | Rule                                | Evidence             |
| --------- | ----------------------------------- | -------------------- |
| Standard  | release only inside approved window | `change_window_id`   |
| Freeze    | market open/close + major events    | `freeze.calendar`    |
| Emergency | P1-only + exec approval             | `freeze.override_id` |

Notes:

- Align windows with the trading calendar and L1 SLA windows.
- All overrides must be logged in the audit sink.
