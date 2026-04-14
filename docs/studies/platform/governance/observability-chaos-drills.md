---
Status: stable
Date: 2026-04-14
---

# Observability and Contracts: Chaos Drills

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-09.04 Fault Injection and Chaos Drills

Goal: verify HA, replay, degradation, and recovery in controlled conditions.

Scenarios (examples):

| Scenario          | Impact          | Acceptance                                                                                                |
| ----------------- | --------------- | --------------------------------------------------------------------------------------------------------- |
| compute node down | query jitter    | RTO meets tier baseline (per GOV-07.03 in [`compliance-backup-restore.md`](compliance-backup-restore.md)) |
| stream disconnect | L1 latency rise | auto reconnect + patch                                                                                    |
| DFS disk full     | write failures  | alert + fast expansion                                                                                    |
| network jitter    | watermark delay | stable degraded output                                                                                    |
| schema mismatch   | publish failure | gate blocks                                                                                               |

Drill record (JSON):

```json
{
  "drill_id": "chaos_YYYYMMDD_001",
  "scenario": "stream_disconnect",
  "start_ts": "YYYY-MM-DDTHH:MM:SSZ",
  "end_ts": "YYYY-MM-DDTHH:MM:SSZ",
  "impact": "e2e_latency_p99 +policy.drill.delta_s",
  "rto_s": "policy.drill.rto_s_target",
  "result": "pass",
  "notes": "auto_reconnect ok, patch backlog cleared"
}
```

Notes:

- Cover both peak and off-peak windows.
- Drill results go into runbooks and audit stores.
- Drill evidence supports release gates per GOV-04.07 in
  [`release-release-acceptance.md`](release-release-acceptance.md) and the checklist per GOV-03.03
  in [`operations-drill-checklist.md`](operations-drill-checklist.md).