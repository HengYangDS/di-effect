# RACI - Registry, Orchestration, Runtime

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Clarify ownership across submission, promotion, and execution.

Key takeaways:

- Analysts own scripts; developers own orchestration.
- Platform owns approval and environment policy.
- Runtime executes with service accounts.

| Activity               | Analyst | Developer | Platform | Runtime |
| ---------------------- | ------- | --------- | -------- | ------- |
| Script authoring       | R/A     | -         | -        | -       |
| Script approval        | -       | -         | R/A      | -       |
| Pipeline orchestration | -       | R/A       | C        | -       |
| Env config             | -       | C         | R/A      | -       |
| Execution              | -       | -         | C        | R/A     |
| Audit export           | -       | C         | R/A      | R       |

Notes:

- R = Responsible.
- A = Accountable.
- C = Consulted.
