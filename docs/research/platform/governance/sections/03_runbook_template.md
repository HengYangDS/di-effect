# 03 Metadata and Runbooks: Runbook Template

## 3.2 L1/L2/L3 Runbook Template

| Tier | Trigger | Action | Rollback/Degrade | Owner |
| --- | --- | --- | --- | --- |
| L1 | e2e P99 > L1 baseline (see GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`) | isolate resources + watermark tune | degrade to minute-only | platform/data |
| L1 | patch backlog > threshold | pause publish + backfill | rollback to prior version | data |
| L2 | delay > L2 baseline (see GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`) | expand queue + limit concurrency | degrade to L3 baseline window (see GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`) | platform |
| L3 | delay > L3 baseline (see GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`) | rerun failed jobs | degrade to snapshot | data |

Notes:

- L1 response must stabilize within the P0 window in GOV-06.01 (`docs/research/platform/governance/sections/06_incident_escalation.md`).
- L2/L3 allow manual intervention but require audit records.
