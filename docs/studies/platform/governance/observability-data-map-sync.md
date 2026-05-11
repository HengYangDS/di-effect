# Observability and Contracts: Data Map Sync

- **Last Updated**: 2026-03-27

## GOV-09.03 Data Map Sync and Lineage Updates

Triggers:

- Dataset release refreshes data map.
- Replay/revise tasks update lineage.
- Access changes refresh scope.

Sync cadence:

| Type     | Frequency                                                                                                 | Notes             |
| -------- | --------------------------------------------------------------------------------------------------------- | ----------------- |
| metadata | real-time/near-real-time                                                                                  | event-driven      |
| lineage  | daily                                                                                                     | backfill-friendly |
| health   | aligned to GOV-09.01 in [observability-sla-metrics.md](./observability-sla-metrics.md) SLA metric windows | monitoring-driven |

Notes:

- Data map updates keep version history.
- Lineage changes reference `event_id`.
- Lineage event format is defined per GOV-02.06 in
  [quality-lineage-events.md](./quality-lineage-events.md).
