# 01 Data Products and Examples: Hot Path Products

- **Last Updated**: 2026-02-20

______________________________________________________________________

## GOV-01.01 L1 Hot Path Data Products (tick/snapshot/minute)

| dataset_id              | tier | sla_s (freshness/publish)                           | storage (retention/partition)                  | notes                                                                                              |
| ----------------------- | ---- | --------------------------------------------------- | ---------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| ds://market/tick_rt     | Gold | policy.sla.l1.baseline_s / policy.sla.l1.baseline_s | `lifecycle.retention_days` + archive; date+sym | e2e P99 per GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md` baseline |
| ds://market/snapshot_rt | Gold | policy.sla.l1.baseline_s / policy.sla.l1.baseline_s | `lifecycle.retention_days` + archive; date+sym | depth can be trimmed                                                                               |
| ds://market/minute_rt   | Gold | policy.sla.l1.baseline_s / policy.sla.l1.baseline_s | `lifecycle.retention_days` + archive; date+sym | patch window per runbook                                                                           |

Notes:

- `publish_sla_s` measures event_time to external availability.
- Historical data beyond hot storage goes to object storage with PIT traceability.
- Resolve `policy.sla.l1.baseline_s` to the baselines per GOV-06.07 in `docs/research/platform/governance/sections/06_sla_baselines.md`.
- Retention baselines follow SSOT in `../../../../ssot/guides/data-platform/16_QUANT_PLATFORM_BLUEPRINT.md`.
