# Data Platform - Operations Runbook - Incident Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-04-18
- **Reference map**: [Data Platform Guide](../README.md)
- **Back**: [Data Platform Guide](../README.md)

## Contents

- [Purpose](#purpose)
- [Template (Minimal)](#template-minimal)
- [Flow (Alert -> Ticket -> Postmortem)](#flow-alert---ticket---postmortem)
- [Escalation and On-Call Collaboration (Minimal)][ref-1]

---

## Canonical Successors

- [`packages/di-effect-data/docs/operations/incident-template.md`](../../../../packages/di-effect-data/docs/operations/incident-template.md)

---

## Notes

| Field              | Description                       |
| ------------------ | --------------------------------- |
| Incident ID        | unique id                         |
| Start time         | incident start (UTC)              |
| Affected datasets  | dataset ids                       |
| Trigger            | signal(s) and thresholds          |
| Source status      | primary + fallback health         |
| Degradation status | `source.degraded` true/false      |
| Staleness          | `data.freshness.s` and max stale  |
| Owner              | `ownership.team`                  |
| Actions            | failover, replay, rollback        |
| Resolution         | restored primary, back within SLA |
| Evidence           | audit events + dashboards         |
| Postmortem         | link to review                    |

Notes:

- Use this template for failover drills and real incidents.
- Attach audit payloads from Source Failover Audit Payload (Minimal) when available.

---

## Flow (Alert -> Ticket -> Postmortem)

| Step | Action                       | Output                    |
| ---- | ---------------------------- | ------------------------- |
| 1    | alert triggers               | alert record              |
| 2    | create ticket + assign owner | incident ticket           |
| 3    | resolve + record evidence    | resolution + audit links  |
| 4    | postmortem review            | review doc + action items |

Notes:

- Keep the postmortem lightweight for Bronze tier; full review for Gold.

---

## Escalation and On-Call Collaboration (Minimal)

> **Goal**: Keep response ownership explicit and time-bound.

| Severity | Trigger (example)          | Response target      | Owner          | Comms                           |
| -------- | -------------------------- | -------------------- | -------------- | ------------------------------- |
| P1       | SLA breach, quality fail   | mitigate < 5 min     | platform + ops | incident channel + stakeholders |
| P2       | backlog growth, lag breach | acknowledge < 30 min | platform       | ticket + update                 |
| P3       | non-critical drift         | acknowledge < 1 day  | owner          | weekly report                   |

Notes:

- Route by `catalog.tier` (gold pages by default).
- Always attach `run_id` + `release.version` in alerts.

[ref-1]: #escalation-and-on-call-collaboration-minimal
