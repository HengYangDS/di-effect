# Source Failover and Degradation (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Keep pipelines available without hiding data risk.

Key takeaways:

- Primary/secondary is explicit and ordered.
- Failover is adapter-owned and audit-visible.
- Degradation is time-bounded and never silent.

Minimal policy keys (see Policy DSL - Metadata Keys):

- `source.candidates`, `source.failover.mode`
- `source.degrade.policy`, `source.degrade.max_staleness_s`

Operational rules (minimal):

| Trigger                       | Action                        | Evidence                    |
| ----------------------------- | ----------------------------- | --------------------------- |
| primary unhealthy             | failover to next candidate    | audit event + source used   |
| no healthy candidates         | degrade if allowed, else fail | audit event + degraded=true |
| degraded output age too large | fail fast + page              | freshness breach            |

Notes:

- Use `source.failover.mode=manual` for regulated datasets.
- Degraded runs should lower `quality.severity` to warn unless explicitly approved.
- The failover flow is defined in
  [Data Platform - Connectors and IO - Schema and
  Checkpoint](../../../04_CONNECTORS/02_SCHEMA_CHECKPOINT.md#multi-source-failover-and-degradation-minimal).
