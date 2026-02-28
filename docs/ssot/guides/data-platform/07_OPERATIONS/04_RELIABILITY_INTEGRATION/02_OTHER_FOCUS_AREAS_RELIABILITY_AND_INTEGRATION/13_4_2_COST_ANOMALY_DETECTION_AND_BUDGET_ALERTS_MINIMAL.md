# 4.2 Cost Anomaly Detection and Budget Alerts (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Detect unexpected cost spikes before they impact budgets.

| Signal                 | Trigger              | Action                   | Evidence      |
| ---------------------- | -------------------- | ------------------------ | ------------- |
| `cost.daily`           | > 1.2x baseline      | alert owner              | cost report   |
| `cost.variance_pct`    | > 30% week-over-week | investigate              | incident note |
| `budget.remaining_pct` | < 20%                | freeze non-critical runs | change log    |

Notes:

- Use `ownership.team` and `resource.queue` tags for attribution.
- Budget overrides require approval and audit log entry.
