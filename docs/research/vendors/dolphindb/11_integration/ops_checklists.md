# 13 Delivery Readiness: Ops Checklists

## DDB-13.01 Common Troubleshooting Checklist

- Subscription lag rising: check backlog and network health.

- Query jitter: verify partition pruning and resource contention.

- Write failures: check permissions and disk capacity.

- **Last Updated**: 2026-02-20

---

## DDB-13.02 Production Go-Live Checklist (Short)

- Confirm version and compatibility level.
- Enable HA for critical stream tables.
- Validate subscription recovery and replay paths.
- SLA dashboards and alerts ready (aligned to DDB-07.05 in
  `../02_poc_planning/acceptance_metrics.md` and GOV-06.07 in
  `../../../platform/governance/06_sla/sla_baselines.md`).
- Rollback path and incident plan complete.

---

## DDB-13.03 Rollback and Incident Playbook (Template)

- Stop new subscriptions and writes.
- Switch to prior platform or previous tables.
- Replay to fill gaps after recovery.
