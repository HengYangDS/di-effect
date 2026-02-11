# 10 Ops Productization: Release and Change Management

## 10.3 Release and Change Management

- Verify compatibility levels and change lists pre-upgrade.
- Regression-test critical scripts.
- Use canary releases for production upgrades.

### 10.3.1 Production change gate template

| Gate | Minimum requirement | Audit fields |
| --- | --- | --- |
| Change request | impact analysis, replay window | `release.version`, `ownership.team` |
| Canary | 10% traffic or 1-2 trading days | `canary.percent`, `canary.window` |
| Gate | `quality.pass` and SLA compliance | `obs.freshness_sla_s`, `quality.profile` |
| Rollback | trigger conditions and target | `rollback.trigger`, `rollback.target` |

Notes:

- High-impact changes include lineage diff and impact scope.
- Gate rules align with runbook to avoid double standards.
