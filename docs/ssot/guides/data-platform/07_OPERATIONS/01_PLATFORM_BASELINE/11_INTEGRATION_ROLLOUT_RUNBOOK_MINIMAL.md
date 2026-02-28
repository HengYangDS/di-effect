# Integration Rollout Runbook (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../01_PLATFORM_BASELINE.md](../01_PLATFORM_BASELINE.md)

> **Goal**: Provide a short, repeatable rollout path for new integrations.

| Step | Action                                    | Evidence                     | Owner            |
| ---- | ----------------------------------------- | ---------------------------- | ---------------- |
| 1    | register dataset + schema                 | catalog entry visible        | platform         |
| 2    | enable lineage emit                       | lineage graph renders        | platform         |
| 3    | enable quality checks + thresholds        | quality report pass          | data owner       |
| 4    | validate audit sink + access controls     | audit events received        | governance       |
| 5    | set SLOs (`obs.*`, `sla.*`)               | dashboard green              | platform         |
| 6    | run PIT/backfill replay (if applicable)   | replay diff within threshold | ops              |
| 7    | promote to prod (release + rollback plan) | release record in registry   | platform + owner |

Notes:

- Use Appendix Q as the acceptance checklist (see
  [../90_APPENDIX.md](../90_APPENDIX.md#appendix-q-integration-acceptance-checklist-minimum)).
- Reference [../12_INTEGRATION_RECOMMENDATIONS.md](../12_INTEGRATION_RECOMMENDATIONS.md) for landing
  templates.
- Use Appendix R for canary/rollback template (see
  [../90_APPENDIX.md](../90_APPENDIX.md#appendix-r-canary-and-rollback-template-minimal)).

---
