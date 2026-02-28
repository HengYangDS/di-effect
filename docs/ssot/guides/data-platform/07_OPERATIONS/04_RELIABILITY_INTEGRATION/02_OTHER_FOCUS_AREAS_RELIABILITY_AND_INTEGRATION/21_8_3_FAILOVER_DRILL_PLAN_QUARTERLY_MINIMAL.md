# 8.3 Failover Drill Plan (Quarterly, Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Validate failover behavior before an incident.

Plan (minimal):

| Step | Action                              | Evidence                              |
| ---- | ----------------------------------- | ------------------------------------- |
| 1    | choose a representative pipeline    | drill ticket                          |
| 2    | simulate primary outage             | source health check log               |
| 3    | verify auto/manual failover         | audit event + `source.failover.count` |
| 4    | validate freshness + quality bounds | `data.freshness.s`, `quality.pass`    |
| 5    | restore primary and clear degrade   | `source.degraded=false`               |

Notes:

- Run drills on non-peak windows.
- Record results in the audit sink and attach to the drill ticket.
