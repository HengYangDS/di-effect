# 09 Observability and Contracts: Data Map Sync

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
| health | aligned to 9.1 SLA metric windows | monitoring-driven |

Notes:

- Data map updates keep version history.
- Lineage changes reference `event_id`.
- Lineage event format is defined in 2.6.
