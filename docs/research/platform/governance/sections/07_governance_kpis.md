# 07 Quality and Reliability: Governance KPIs

## 7.6 Governance KPIs

| KPI | Meaning | Target |
| --- | --- | --- |
| gold_sla_pass_rate | Gold dataset SLA pass rate | `policy.kpi.target.gold_sla_pass_pct` |
| quality_gate_pass | quality gate pass rate | `policy.kpi.target.quality_pass_pct` |
| replay_success_rate | replay success rate | `policy.kpi.target.replay_success_pct` |
| cost_per_dataset | monthly cost per dataset | decreasing |
| incident_mttr | mean time to recover | `policy.kpi.target.incident_mttr` |

Notes:

- Tie KPIs to data map health for a single view.
- Exec dashboards show KPIs; ops dashboards keep detail.
- Align KPI targets with SLA baselines in 6.7 and incident windows in 6.1.
- Resolve KPI target placeholders via governance policy.
