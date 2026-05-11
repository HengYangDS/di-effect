---
Status: stable
Date: 2026-04-14
---

# Data Products and Examples: Hot Path Products

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-03-27

## GOV-01.01 L1 Hot Path Data Products (tick/snapshot/minute)

| dataset_id              | tier | sla_s (freshness/publish)                           | storage (retention/partition)                  | notes                                                                            |
| ----------------------- | ---- | --------------------------------------------------- | ---------------------------------------------- | -------------------------------------------------------------------------------- |
| ds://market/tick_rt     | Gold | policy.sla.l1.baseline_s / policy.sla.l1.baseline_s | `lifecycle.retention_days` + archive; date+sym | e2e P99 per GOV-06.07 in [sla-sla-baselines.md](./sla-sla-baselines.md) baseline |
| ds://market/snapshot_rt | Gold | policy.sla.l1.baseline_s / policy.sla.l1.baseline_s | `lifecycle.retention_days` + archive; date+sym | depth can be trimmed                                                             |
| ds://market/minute_rt   | Gold | policy.sla.l1.baseline_s / policy.sla.l1.baseline_s | `lifecycle.retention_days` + archive; date+sym | patch window per runbook                                                         |

Notes:

- `publish_sla_s` measures event_time to external availability.
- Historical data beyond hot storage goes to object storage with PIT traceability.
- Resolve `policy.sla.l1.baseline_s` to the baselines per GOV-06.07 in
  [sla-sla-baselines.md](./sla-sla-baselines.md).
- Retention baselines follow SSOT in
  [../../../guides/data-platform/quant-platform-blueprint.md][ref-1].

[ref-1]: ../../../guides/data-platform/quant-platform-blueprint.md
