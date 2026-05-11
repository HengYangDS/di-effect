---
Status: stable
Date: 2026-04-14
---

# Metadata and Runbooks: Drill Checklist

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-03-27

## GOV-03.03 Replay/Degrade/Rollback Drill Checklist

| Drill              | Frequency   | Goal                   | Acceptance                                                                                                   |
| ------------------ | ----------- | ---------------------- | ------------------------------------------------------------------------------------------------------------ |
| L1 hot path replay | monthly     | stable patch mechanism | PIT gap = 0 (per GOV-04.07 in [release-release-acceptance.md](./release-release-acceptance.md))              |
| Schema rollback    | quarterly   | rollback is executable | within P1 window (per GOV-06.01 in [operations-incident-escalation.md](./operations-incident-escalation.md)) |
| Access revoke      | monthly     | audit and revoke       | within P0 window (per GOV-06.01 in [operations-incident-escalation.md](./operations-incident-escalation.md)) |
| Hot/cold migration | semi-annual | cost control           | no query degradation                                                                                         |

Notes:

- Drill outputs enter runbook records.
- Include both peak and off-peak sessions.
- Drill evidence supports release gates per GOV-04.07 in
  [release-release-acceptance.md](./release-release-acceptance.md) and chaos drills per GOV-09.04 in
  [observability-chaos-drills.md](./observability-chaos-drills.md).
