# 8.2 Failover/Degrade Runbook (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Provide a short, repeatable response when primary sources fail.

Triggers:

- `source.failover.count` > 0
- `source.degraded=true`
- `data.freshness.s` > `obs.freshness_sla_s`

Runbook (minimal):

| Step | Action                                  | Evidence                            | Exit criteria               |
| ---- | --------------------------------------- | ----------------------------------- | --------------------------- |
| 1    | confirm primary outage                  | source health check logs            | issue confirmed             |
| 2    | fail over to next candidate             | audit event with chosen source      | data available              |
| 3    | if no candidates, enable degradation    | audit event + staleness window      | output within max staleness |
| 4    | run quality + volume checks             | `quality.pass`, `data.volume.rows`  | within bounds               |
| 5    | notify owners + open incident           | ticket + `ownership.team`           | tracking created            |
| 6    | restore primary and disable degradation | audit event + freshness back to SLA | `source.degraded=false`     |

Notes:

- Use `source.failover.mode=manual` for critical datasets; require approval before step 2.
- If `source.degrade.max_staleness_s` is breached, fail fast and page.
