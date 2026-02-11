# 06 SLA and Supplier Management: SLA Baselines

## 6.7 SLA Baselines (L1/L2/L3)

Default SLA baselines used across governance templates and examples:

| Tier | Delivery target | Latency target (P99) | Coverage | Notes |
| --- | --- | --- | --- | --- |
| L1 | <= 5s freshness | <= 5s end-to-end | >= 95% trading hours | gold hot path default |
| L2 | <= 15m availability | <= 15m end-to-end | trading hours | warm path default |
| L3 | <= 24h availability | <= 24h end-to-end | daily batch | cold path default |

Notes:

- Override per dataset via SLA contracts and data map fields.
- Template placeholders `l1_baseline_*`, `l2_baseline_*`, `l3_baseline_*` resolve to this table (convert units as needed).
- Changes to baselines must be audited and reflected in runbooks.
