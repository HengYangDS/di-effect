---
Status: stable
Date: 2026-04-14
---

# Ops Productization: Release and Change Management

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-10.03 Release and Change Management

- Verify compatibility levels and change lists pre-upgrade.
- Regression-test critical `di-effect ...` command-plane entries.
- Use canary releases for production upgrades.

### DDB-10.03.01 Production change gate template

| Gate           | Minimum requirement                                | Audit fields                             |
| -------------- | -------------------------------------------------- | ---------------------------------------- |
| Change request | impact analysis, replay window                     | `release.version`, `ownership.team`      |
| Canary         | policy-defined traffic share or trading-day window | `canary.percent`, `canary.window`        |
| Gate           | `quality.pass` and SLA compliance                  | `obs.freshness_sla_s`, `quality.profile` |
| Rollback       | trigger conditions and target                      | `rollback.trigger`, `rollback.target`    |

Notes:

- High-impact changes include lineage diff and impact scope.
- Gate rules align with runbook to avoid double standards.
- Metadata keys in the gate table are registered in SSOT (Policy DSL - Metadata Keys in
  [`appendix.md#policy-dsl---metadata-keys`][ref-1]).

[ref-1]: ../../../guides/data-platform/appendix.md#policy-dsl---metadata-keys
