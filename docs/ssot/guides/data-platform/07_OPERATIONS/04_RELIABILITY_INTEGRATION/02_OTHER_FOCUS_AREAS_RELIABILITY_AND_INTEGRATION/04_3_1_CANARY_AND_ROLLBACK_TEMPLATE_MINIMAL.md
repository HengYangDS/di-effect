# 3.1 Canary and Rollback Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Provide a safe release pattern without heavyweight machinery.

| Phase    | Action                             | Success signal                    | Rollback trigger            |
| -------- | ---------------------------------- | --------------------------------- | --------------------------- |
| Canary   | route 5-10% of runs to new release | `quality.pass` + stable freshness | `quality.pass=false` or lag |
| Observe  | watch 1-3 cycles (per SLA)         | no drift in volume/latency        | `data.cdc.lag_s` > SLA      |
| Promote  | increase to 100%                   | SLO dashboards green              | any P1/P2 alert             |
| Rollback | restore prior `release.version`    | diff within threshold             | repeated failures           |

Notes:

- Keep canary duration aligned with `obs.freshness_sla_s`.
- Always retain prior script hashes for immediate rollback.
- Record canary decisions in the audit sink.
