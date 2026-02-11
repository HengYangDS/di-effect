# 01 Data Products and Examples: Hot Path Products

## 1.1 L1 Hot Path Data Products (tick/snapshot/minute)

| dataset_id | tier | freshness_sla_s | publish_sla_s | retention | partition | notes |
| --- | --- | --- | --- | --- | --- | --- |
| ds://market/tick_rt | Gold | l1_baseline_s | l1_baseline_s | hot 30d + archive | date+sym | e2e P99 per 6.7 baseline |
| ds://market/snapshot_rt | Gold | l1_baseline_s | l1_baseline_s | hot 30d + archive | date+sym | depth can be trimmed |
| ds://market/minute_rt | Gold | l1_baseline_s | l1_baseline_s | hot 180d + archive | date+sym | patch window per runbook |

Notes:

- `publish_sla_s` measures event_time -> external availability.
- Historical data beyond hot storage goes to object storage with PIT traceability.
- Resolve `l1_baseline_s` to the baselines in 6.7.
