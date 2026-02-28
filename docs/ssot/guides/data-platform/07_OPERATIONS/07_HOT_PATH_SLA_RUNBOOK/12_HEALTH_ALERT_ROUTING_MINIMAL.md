# Health Alert Routing (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../07_HOT_PATH_SLA_RUNBOOK.md](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Route alerts based on health status without changing runbook logic.

Routing defaults:

| Status | Score | Example trigger            | Response target               |
| ------ | ----- | -------------------------- | ----------------------------- |
| green  | >= 90 | all SLAs met               | routine monitoring            |
| yellow | 75-89 | P99 near threshold         | acknowledge within 30 minutes |
| red    | < 75  | SLA breach or quality fail | mitigate within 5 minutes     |

Notes:

- Alert thresholds must match the runbook and tier rules.
- `status` is for routing only; mitigation follows the runbook playbook.

---
