# 8.4 Failover Alerting Policy (Env + Tier, Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Keep failover noise low while preserving safety.

| Signal/Condition                           | Dev              | Test             | Prod (Gold/Silver/Bronze)    |
| ------------------------------------------ | ---------------- | ---------------- | ---------------------------- |
| `source.failover.count` > 0                | warn             | ticket           | page / ticket / warn         |
| `source.degraded=true`                     | warn             | ticket           | page / ticket / warn         |
| `data.freshness.s` > `obs.freshness_sla_s` | warn             | ticket           | page / ticket / warn         |
| `staleness_s` > `source.degrade.max_*`     | fail fast + page | fail fast + page | fail fast + page (all tiers) |

Notes:

- Gold tier pages on any failover/degrade event; Silver is ticket; Bronze is warn.
- Use Default Thresholds (Minimal) and Tier-to-Threshold Matrix (Minimal) for default thresholds
  and tier overrides.
