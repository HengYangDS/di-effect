# 11. Multi-Cloud and Multi-Env Migration

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Keep migrations predictable and reversible.

| Step    | Action        | Notes                 |
| ------- | ------------- | --------------------- |
| Plan    | diff configs  | isolate env overrides |
| Dry run | replay window | compare checksums     |
| Cutover | pin release   | rollback path ready   |

Notes:

- Keep env config in external YAML or typed config.
- Always pin `release.version` for migrations.

Config layering (recommended):

| Layer  | Owner    | Scope           | Example             |
| ------ | -------- | --------------- | ------------------- |
| Base   | platform | shared defaults | `resource.*`        |
| Env    | ops      | dev/test/prod   | `trigger.*`         |
| Region | infra    | residency       | `governance.region` |
| Secret | security | credentials     | vault ref           |

Migration modes:

| Mode           | Use                | Risk   | Notes           |
| -------------- | ------------------ | ------ | --------------- |
| Dual run       | validation         | low    | compare outputs |
| Canary         | limited partitions | medium | fast rollback   |
| Blue/green     | cutover            | medium | isolate risk    |
| Lift-and-shift | infra move         | high   | re-validate     |
