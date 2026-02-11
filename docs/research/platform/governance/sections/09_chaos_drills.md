# 09 Observability and Contracts: Chaos Drills

## 9.4 Fault Injection and Chaos Drills

Goal: verify HA, replay, degradation, and recovery in controlled conditions.

Scenarios (examples):

| Scenario | Impact | Acceptance |
| --- | --- | --- |
| compute node down | query jitter | RTO meets tier baseline (see 7.3) |
| stream disconnect | L1 latency rise | auto reconnect + patch |
| DFS disk full | write failures | alert + fast expansion |
| network jitter | watermark delay | stable degraded output |
| schema mismatch | publish failure | gate blocks |

Drill record (JSON):

```json
{
  "drill_id": "chaos_20260210_001",
  "scenario": "stream_disconnect",
  "start_ts": "2026-02-10T10:00:00Z",
  "end_ts": "2026-02-10T10:12:00Z",
  "impact": "e2e_latency_p99 +1.8s",
  "rto_s": 55,
  "result": "pass",
  "notes": "auto_reconnect ok, patch backlog cleared"
}
```

Notes:

- Cover both peak and off-peak windows.
- Drill results go into runbooks and audit stores.
- Drill evidence supports release gates in 4.7 and the checklist in 3.3.
