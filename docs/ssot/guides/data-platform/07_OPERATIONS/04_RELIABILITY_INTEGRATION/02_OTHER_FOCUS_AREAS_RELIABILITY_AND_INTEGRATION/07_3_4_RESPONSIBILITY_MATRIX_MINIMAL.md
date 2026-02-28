# 3.4 Responsibility Matrix (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Clarify ownership for L1/L2/L3 operations.

| Role              | L1                  | L2                      | L3                | Notes                     |
| ----------------- | ------------------- | ----------------------- | ----------------- | ------------------------- |
| Platform          | SLA/compute         | orchestration stability | archive/replay    | unified runbook ownership |
| Data engineering  | ingest/processing   | enrich/clean            | PIT/CDC           | data correctness          |
| Research/analysis | validation/feedback | quality acceptance      | factor validation | business sign-off         |
| Ops               | monitoring/alerts   | monitoring/alerts       | monitoring/alerts | on-call coverage          |

Notes:

- `ownership.team` is the operational owner; `catalog.owner` is the data product owner.
- Escalation uses the incident template and audit events.
