# 2. Alerting Strategy and Tiering

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Reduce noise while keeping incidents actionable.

| Severity | Signal                 | Action          | TTL       |
| -------- | ---------------------- | --------------- | --------- |
| P1       | `pit.gap.count` > 0    | page + freeze   | immediate |
| P2       | `data.cdc.lag_s` > SLA | ticket + replay | 1 hour    |
| P3       | `quality.pass` warn    | notify owner    | 1 day     |

Notes:

- Include `release.version` and `ownership.team` in alerts.
- Suppress duplicates within the same window.

Alerting hygiene:

- Use a 10-15 min debounce window for flapping signals.
- Page only on P1/P2; P3 is async.
- Auto-close alerts when `pit.gap.count` is 0 for the window.

Escalation rules:

- P1: page SRE immediately, freeze compaction, open incident.
- P2: notify platform + schedule replay.
- P3: notify owner, track in weekly report.

Data map alert thresholds:

| Severity | Signal                   | Threshold | Action          | Notes                   |
| -------- | ------------------------ | --------- | --------------- | ----------------------- |
| P1       | `lineage.coverage_pct`   | < 0.95    | page + freeze   | gold tier only          |
| P1       | `lineage.gap.count`      | > 0       | page + replay   | break in expected edges |
| P2       | `lineage.refresh.lag_s`  | > SLA     | ticket + resync | refresh cadence breach  |
| P2       | `catalog.refresh.lag_s`  | > SLA     | ticket + resync | metadata staleness      |
| P3       | `data.map.index.lag_s`   | > SLA     | notify owner    | search/index lag        |
| P3       | `data.map.ui.error_rate` | > 1%      | notify owner    | UI reliability          |
