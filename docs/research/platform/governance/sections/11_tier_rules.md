# 11 Change and FinOps: Tier Rules

## 11.6 Product Tier Upgrade/Downgrade Rules

- Define thresholds for upgrading (SLA pass, quality stability).
- Define downgrade triggers (persistent SLA breaches, cost overruns).
- Record tier changes with audit events and notification.

Notes:

- Use SLA baselines in 6.7 and quality gates in 2.3 to define thresholds.
- Track evidence with 9.1 SLA and quality metrics.

## 11.7 Policy Placeholder Registry

Use stable placeholder names in templates and resolve values via governance policy.

| Placeholder | Usage |
| --- | --- |
| `policy.tier.{l1,l2,external}.query.{concurrency,scan_gb,timeout_s}` | query limits (5.6) |
| `policy.tier.{l1,l2,external}.api.{qps,burst_qps,concurrency}` | API rate limits (6.2) |
| `policy.sla.availability_pct` | SLA contract availability target (6.2) |
| `policy.sla.l{1,2,3}.baseline_s` | SLA baseline targets (6.7) |
| `policy.sla.l1.baseline_ms` | L1 baseline in ms (6.7) |
| `policy.sla.l1.budget.{ingest_pct,normalize_pct,aggregate_pct,publish_pct}` | L1 SLA budget allocation (vendor budget templates) |
| `policy.job.{retry_default,timeout_s_default}` | job defaults (5.3) |
| `policy.kpi.target.{gold_sla_pass_pct,quality_pass_pct,replay_success_pct,incident_mttr}` | governance KPI targets (7.6) |
| `policy.drift.{psi_threshold,ks_threshold,quantile_multiplier}` | drift thresholds (7.1) |
| `policy.feature.{window_default,ttl_default,parity_diff_threshold_gold}` | feature monitoring defaults (8.1) |
| `policy.capacity.headroom_pct` | capacity forecast buffer (4.6) |
| `policy.roll.{days_before_expiry,volume_share_pct}` | roll thresholds (8.3) |
| `policy.metric.window.{fast,hourly,daily,default}` | metric windows (9.1, 5.5) |
| `policy.drill.{rto_s_target,delta_s}` | chaos drill targets (9.4) |

Notes:

- Keep placeholder names stable; update values via governance change control.
- Record changes in change announcements and audit events when they affect SLAs.
