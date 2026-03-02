# Audit Failure Handling

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Governance and
  Observability](../06_GOVERNANCE_OBSERVABILITY.md)

> **Goal**: Ensure audit events never block critical runs without visibility.

Key takeaways:

- Audit failures degrade with traceability.
- Governance failures are fail-fast in prod.
- Observability failures should not block execution.

| Scenario                 | Policy            | Rationale             |
| ------------------------ | ----------------- | --------------------- |
| Audit sink down          | buffer + retry    | preserve traceability |
| Governance hook fails    | fail fast in prod | compliance            |
| Observability hook fails | warn + continue   | availability          |

Notes:

- Buffer size and retry policy are adapter settings.
- Emit `audit.degraded` signal (metric + event) on fallback.
