---
Status: stable
Date: 2026-04-14
---

# Delivery Readiness: Ops Checklists

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


## DDB-13.01 Common Troubleshooting Checklist

- Subscription lag rising: check backlog and network health.
- Query jitter: verify partition pruning and resource contention.
- Write failures: check permissions and disk capacity.
- **Last Updated**: 2026-03-27

---

## DDB-13.02 Production Go-Live Checklist (Short)

- Confirm version and compatibility level.
- Enable HA for critical stream tables.
- Validate subscription recovery and replay paths.
- SLA dashboards and alerts ready (aligned to DDB-07.05 in
  [poc-planning-acceptance-metrics.md](./poc-planning-acceptance-metrics.md) and GOV-06.07 in
  [../../platform/governance/sla-sla-baselines.md][ref-1]).
- Rollback path and incident plan complete.

---

## DDB-13.03 Rollback and Incident Playbook (Template)

- Stop new subscriptions and writes.
- Switch to prior platform or previous tables.
- Replay to fill gaps after recovery.

[ref-1]: ../../platform/governance/sla-sla-baselines.md
