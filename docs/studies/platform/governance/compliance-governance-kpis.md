---
Status: stable
Date: 2026-04-14
---

# Quality and Reliability: Governance KPIs

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## GOV-07.06 Governance KPIs

| KPI                 | Meaning                    | Target                                 |
| ------------------- | -------------------------- | -------------------------------------- |
| gold_sla_pass_rate  | Gold dataset SLA pass rate | `policy.kpi.target.gold_sla_pass_pct`  |
| quality_gate_pass   | quality gate pass rate     | `policy.kpi.target.quality_pass_pct`   |
| replay_success_rate | replay success rate        | `policy.kpi.target.replay_success_pct` |
| cost_per_dataset    | monthly cost per dataset   | decreasing                             |
| incident_mttr       | mean time to recover       | `policy.kpi.target.incident_mttr`      |

Notes:

- Tie KPIs to data map health for a single view.
- Exec dashboards show KPIs; ops dashboards keep detail.
- Align KPI targets with SLA baselines per GOV-06.07 in
  [`sla-sla-baselines.md`](sla-sla-baselines.md) and incident windows per GOV-06.01 in
  [`operations-incident-escalation.md`](operations-incident-escalation.md).
- Resolve KPI target placeholders via governance policy.