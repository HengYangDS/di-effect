---
Status: stable
Date: 2026-04-14
---

# Observability and Contracts: Anomaly Response

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-09.07 Anomaly Detection and Self-Healing

Goal: reduce MTTR through automation.

Signals:

- `e2e_latency_ms_p99`, `backlog_rows`, `write_error_rate`.
- `quality_pass`, `pit_gap_count`, `sub_error_rate`.

Self-healing actions (example):

| Trigger           | Action                | Guard                                                                                                              |
| ----------------- | --------------------- | ------------------------------------------------------------------------------------------------------------------ |
| backlog spike     | pause publish + patch | audit event                                                                                                        |
| subscription drop | auto reconnect        | max retries 3                                                                                                      |
| write failures    | switch node           | alert within P0 window (per GOV-06.01 in [`operations-incident-escalation.md`](operations-incident-escalation.md)) |

Notes:

- All actions generate `incident_log` events.
- Failed self-healing escalates to on-call.
- Signal names align with GOV-09.01 in
  [`observability-sla-metrics.md`](observability-sla-metrics.md); escalation follows GOV-06.01 in
  [`operations-incident-escalation.md`](operations-incident-escalation.md) and runbooks per
  GOV-03.02 in [`operations-runbook-template.md`](operations-runbook-template.md).