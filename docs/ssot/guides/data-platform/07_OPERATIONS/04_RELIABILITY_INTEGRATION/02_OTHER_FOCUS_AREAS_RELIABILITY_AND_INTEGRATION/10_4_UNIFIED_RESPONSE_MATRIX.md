# 4. Unified Response Matrix

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Standardize signals, actions, owners, and acceptance criteria.

| Signal                    | Action          | Owner    | Acceptance                 | Notes |
| ------------------------- | --------------- | -------- | -------------------------- | ----- |
| `pit.gap.count` > 0       | freeze + replay | platform | `quality.pass`             | P1    |
| `quality.pass=false`      | block publish   | owner    | `quality.pass=true`        | P3    |
| `data.cdc.lag_s` > SLA    | replay window   | ops      | `data.cdc.lag_s` \<= SLA   | P2    |
| `merge.conflict_pct` > 5% | quarantine      | owner    | conflict < 1%              | P2    |
| canary fail               | rollback        | platform | `release.version` restored | P1    |
