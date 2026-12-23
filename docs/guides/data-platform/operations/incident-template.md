---
subject: di-effect:guides:data-platform:operations:incident-template
role: template
state: canonical
relations:
  part_of: README.md
---

# Data Platform - Operations - Incident Template

A template for the record of an incident on a platform built with the kit. The kit creates no
incident and sends no alert; the operator fills this in.

---

## Template

| Field             | Description                                        |
| ----------------- | -------------------------------------------------- |
| Incident ID       | unique identifier                                  |
| Start time        | start of the incident, in UTC                      |
| Affected datasets | dataset identifiers                                |
| Trigger           | the signals and thresholds that fired              |
| Source status     | health of the primary source and of any fallback   |
| Staleness         | age of the newest data and the allowed maximum     |
| Owner             | the team in `ownership.team`                       |
| Run               | the run identifier and the `release.version`       |
| Actions           | what was done: switch of source, replay, rollback  |
| Resolution        | when and how the service returned within its level |
| Evidence          | audit events and dashboards                        |
| Review            | link to the review                                 |

---

## Flow

| Step | Action                            | Output                         |
| ---- | --------------------------------- | ------------------------------ |
| 1    | an alert fires                    | alert record                   |
| 2    | open a ticket and assign an owner | incident ticket                |
| 3    | resolve and record the evidence   | resolution with evidence links |
| 4    | review                            | review and action items        |

---

## Escalation

| Severity | Example trigger                          | Response target       | Owner                |
| -------- | ---------------------------------------- | --------------------- | -------------------- |
| P1       | a service level is broken, quality fails | mitigate within 5 min | platform and on-call |
| P2       | a backlog grows, a lag exceeds its bound | acknowledge in 30 min | platform             |
| P3       | drift that is not critical               | acknowledge in 1 day  | dataset owner        |

Route by `catalog.tier`.
