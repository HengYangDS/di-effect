# 03 Metadata and Runbooks: Drill Checklist

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-03.03 Replay/Degrade/Rollback Drill Checklist

| Drill              | Frequency   | Goal                   | Acceptance                                                                                                 |
| ------------------ | ----------- | ---------------------- | ---------------------------------------------------------------------------------------------------------- |
| L1 hot path replay | monthly     | stable patch mechanism | PIT gap = 0 (per GOV-04.07 in `docs/research/platform/governance/sections/04_release_acceptance.md`)       |
| Schema rollback    | quarterly   | rollback is executable | within P1 window (per GOV-06.01 in `docs/research/platform/governance/sections/06_incident_escalation.md`) |
| Access revoke      | monthly     | audit and revoke       | within P0 window (per GOV-06.01 in `docs/research/platform/governance/sections/06_incident_escalation.md`) |
| Hot/cold migration | semi-annual | cost control           | no query degradation                                                                                       |

Notes:

- Drill outputs enter runbook records.
- Include both peak and off-peak sessions.
- Drill evidence supports release gates per GOV-04.07 in `docs/research/platform/governance/sections/04_release_acceptance.md` and chaos drills per GOV-09.04 in `docs/research/platform/governance/sections/09_chaos_drills.md`.
