# 10 Cross-Region and Lifecycle: Value and Portal

## 10.2 Platform Value and ROI

Goal: quantify platform investment and returns.

Core metrics:

- Research efficiency: backtest cycle time, experiment concurrency.
- Production stability: SLA pass rate, MTTR.
- Cost control: cost per dataset, compression ratio.
- Business output: factor launches, strategy contribution.

Example formula:

- `roi = (incremental_gain - platform_cost) / platform_cost`.

Cadence:

- Monthly: SLA/cost/usage.
- Quarterly: research efficiency and business contribution.

Notes:

- ROI ties to `ownership.team` and product tier.
- Low-ROI datasets enter downgrade/archival review.

## 10.3 Platform Productization and Self-Service Portal

Goal: lower onboarding cost and improve consumption efficiency.

Portal capabilities:

- Dataset search with tier labels (gold/silver/bronze).
- Self-service access request and approvals.
- SLA/quality/lineage visualization.
- Usage and cost visibility.

Self-service flow:

1. Search `dataset_id` and review contract.
2. Submit access request with role selection.
3. Generate API/subscription credentials after approval.
4. Retrieve sample queries and rate limits.

Notes:

- Portal must sync with data map and access control.
- Access and consumption events feed audit and billing.
