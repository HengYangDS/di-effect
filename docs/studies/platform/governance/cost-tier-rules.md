---
Status: stable
Date: 2026-04-14
---

# Change and FinOps: Tier Rules

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


## GOV-11.06 Product Tier Upgrade/Downgrade Rules

- Define thresholds for upgrading (SLA pass, quality stability).
- Define downgrade triggers (persistent SLA breaches, cost overruns).
- Record tier changes with audit events and notification.

Notes:

- Use SLA baselines per GOV-06.07 in [`sla-sla-baselines.md`](sla-sla-baselines.md) and quality
  gates per GOV-02.03 in [`quality-quality-gates.md`](quality-quality-gates.md) to define
  thresholds.
- Track evidence with GOV-09.01 in [`observability-sla-metrics.md`](observability-sla-metrics.md)
  SLA and quality metrics.
- **Last Updated**: 2026-02-20

---

## GOV-11.07 Policy Placeholder Registry

Use stable placeholder names in templates and resolve values via governance policy.

| Placeholder                                                                               | Usage                                                                                                                                                                           |
| ----------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `policy.tier.{l1,l2,external}.query.{concurrency,scan_gb,timeout_s}`                      | query limits GOV-05.06 in [`access-query-governance.md`](access-query-governance.md)                                                                                            |
| `policy.tier.{l1,l2,external}.api.{qps,burst_qps,concurrency}`                            | API rate limits GOV-06.02 in [`sla-sla-contracts.md`](sla-sla-contracts.md)                                                                                                     |
| `policy.sla.availability_pct`                                                             | SLA contract availability target GOV-06.02 in [`sla-sla-contracts.md`](sla-sla-contracts.md)                                                                                    |
| `policy.sla.l{1,2,3}.baseline_s`                                                          | SLA baseline targets GOV-06.07 in [`sla-sla-baselines.md`](sla-sla-baselines.md)                                                                                                |
| `policy.sla.l1.baseline_ms`                                                               | L1 baseline in ms GOV-06.07 in [`sla-sla-baselines.md`](sla-sla-baselines.md)                                                                                                   |
| `policy.sla.l1.budget.{ingest_pct,normalize_pct,aggregate_pct,publish_pct}`               | L1 SLA budget allocation (vendor budget templates)                                                                                                                              |
| `policy.job.{retry_default,timeout_s_default}`                                            | job defaults GOV-05.03 in [`access-job-governance.md`](access-job-governance.md)                                                                                                |
| `policy.kpi.target.{gold_sla_pass_pct,quality_pass_pct,replay_success_pct,incident_mttr}` | governance KPI targets GOV-07.06 in [`compliance-governance-kpis.md`](compliance-governance-kpis.md)                                                                            |
| `policy.drift.{psi_threshold,ks_threshold,quantile_multiplier}`                           | drift thresholds GOV-07.01 in [`quality-quality-drift.md`](quality-quality-drift.md)                                                                                            |
| `policy.feature.{window_default,ttl_default,parity_diff_threshold_gold}`                  | feature monitoring defaults GOV-08.01 in [`observability-feature-model-monitoring.md`](observability-feature-model-monitoring.md)                                               |
| `policy.capacity.headroom_pct`                                                            | capacity forecast buffer GOV-04.06 in [`release-billing-capacity.md`](release-billing-capacity.md)                                                                              |
| `policy.roll.{days_before_expiry,volume_share_pct}`                                       | roll thresholds GOV-08.03 in [`advanced-calendars.md`](advanced-calendars.md)                                                                                                   |
| `policy.metric.window.{fast,hourly,daily,default}`                                        | metric windows GOV-09.01 in [`observability-sla-metrics.md`](observability-sla-metrics.md), GOV-05.05 in [`operations-metric-definitions.md`](operations-metric-definitions.md) |
| `policy.drill.{rto_s_target,delta_s}`                                                     | chaos drill targets GOV-09.04 in [`observability-chaos-drills.md`](observability-chaos-drills.md)                                                                               |

Notes:

- Keep placeholder names stable; update values via governance change control.
- Record changes in change announcements and audit events when they affect SLAs.