# 09 Observability and Contracts: Data Map and Drills

## 9.3 Data Map Sync and Lineage Updates

Triggers:

- Dataset release refreshes data map.
- Replay/revise tasks update lineage.
- Access changes refresh scope.

Sync cadence:

| Type | Frequency | Notes |
| --- | --- | --- |
| metadata | real-time/near-real-time | event-driven |
| lineage | daily | backfill-friendly |
| health | 5m | monitoring-driven |

Notes:

- Data map updates keep version history.
- Lineage changes reference `event_id`.

## 9.4 Fault Injection and Chaos Drills

Goal: verify HA, replay, degradation, and recovery in controlled conditions.

Scenarios (examples):

| Scenario | Impact | Acceptance |
| --- | --- | --- |
| compute node down | query jitter | RTO <= 60s |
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
