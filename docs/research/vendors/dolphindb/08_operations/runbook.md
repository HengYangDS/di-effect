# 10 Ops Productization: Operations Runbook

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-10.07 Operations Runbook (High-Frequency Actions)

### DDB-10.07.01 Daily health checks

- Subscription lag and backlog trend.
- Write stability and error rate.
- Critical view readability and consistency.

### DDB-10.07.02 Subscription incident handling

- Identify upstream vs network issues.
- Rebuild subscriptions from last offset.
- Route late data into patch paths.

### DDB-10.07.03 Backfill workflow

- Confirm window and data domain.
- Replay history and recompute.
- Reconcile and publish fixes.

### DDB-10.07.04 L1 hot path degradation (short list)

| Trigger                                                                                                                  | Signal               | Degrade action                    | Recovery            |
| ------------------------------------------------------------------------------------------------------------------------ | -------------------- | --------------------------------- | ------------------- |
| E2E P99 greater than SLO threshold (per DDB-10.06 in `docs/research/vendors/dolphindb/sections/10_ops_sli_slo.md`)       | `e2e_latency_ms`     | drop heavy metrics, keep OHLCV    | 3 windows stable    |
| publish_delay greater than SLO threshold (per DDB-10.06 in `docs/research/vendors/dolphindb/sections/10_ops_sli_slo.md`) | `publish_delay_ms`   | raise watermark or shorten window | backlog cleared     |
| patch backlog spike                                                                                                      | `patch_backlog_rows` | bulk patch replay                 | backlog low         |
| subscription errors                                                                                                      | `sub_error_rate`     | restart subscription or failover  | subscription stable |
| write failures                                                                                                           | `write_error_rate`   | switch hot standby                | writes stable       |

Notes:

- Record degradation actions with start/end times.
- Trigger backfill and consistency checks after recovery.
- Use the governance runbook template (GOV-03.02 in `docs/research/platform/governance/sections/03_runbook_template.md`) for full procedures.
- Align triggers with metrics per DDB-05.03 in `docs/research/vendors/dolphindb/sections/05_observability_alerting.md` and SLOs per DDB-10.06 in `docs/research/vendors/dolphindb/sections/10_ops_sli_slo.md`.
