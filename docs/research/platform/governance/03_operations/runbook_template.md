# 03 Metadata and Runbooks: Runbook Template

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-03.02 L1/L2/L3 Runbook Template

| Tier | Trigger                                                                                                              | Action                             | Rollback/Degrade                                                                                                  | Owner         |
| ---- | -------------------------------------------------------------------------------------------------------------------- | ---------------------------------- | ----------------------------------------------------------------------------------------------------------------- | ------------- |
| L1   | e2e P99 greater than L1 baseline (per GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`) | isolate resources + watermark tune | degrade to minute-only                                                                                            | platform/data |
| L1   | patch backlog greater than threshold                                                                                 | pause publish + backfill           | rollback to prior version                                                                                         | data          |
| L2   | delay greater than L2 baseline (per GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`)   | expand queue + limit concurrency   | degrade to L3 baseline window (per GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`) | platform      |
| L3   | delay greater than L3 baseline (per GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`)   | rerun failed jobs                  | degrade to snapshot                                                                                               | data          |

Notes:

- L1 response must stabilize within the P0 window per GOV-06.01 in `docs/research/platform/governance/sections/06_incident_escalation.md`.
- L2/L3 allow manual intervention but require audit records.
