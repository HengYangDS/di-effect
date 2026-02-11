# 13 Delivery Readiness: Ops Checklists

## 13.1 Common Troubleshooting Checklist

- Subscription lag rising: check backlog and network health.
- Query jitter: verify partition pruning and resource contention.
- Write failures: check permissions and disk capacity.

## 13.2 Production Go-Live Checklist (Short)

- Confirm version and compatibility level.
- Enable HA for critical stream tables.
- Validate subscription recovery and replay paths.
- SLA dashboards and alerts ready (aligned to 7.5 and governance 6.7).
- Rollback path and incident plan complete.

## 13.3 Rollback and Incident Playbook (Template)

- Stop new subscriptions and writes.
- Switch to legacy platform or prior tables.
- Replay to fill gaps after recovery.
