# 10 Ops Productization: SLI and SLO Templates

## 10.6 SLI/SLO Templates

- SLI: P99 stream latency, P95 query latency, ingest throughput.
- SLO: L1 P99 per 7.5; L2/L3 per governance baselines (6.7).
- SLA: availability and traceability per SLA contracts and baselines.

### 10.6.1 Dataset tier and SLA matrix

| Tier | Use case | L1 E2E P99 | L2 availability | L3 archive | Notes |
| --- | --- | --- | --- | --- | --- |
| Gold | trading/risk | L1 baseline (see 7.5) | L2 baseline (see governance 6.7) | L3 baseline (see governance 6.7) | critical |
| Silver | research/mining | relaxed vs L1 baseline | relaxed vs governance 6.7 | relaxed vs governance 6.7 | tolerable delay |
| Bronze | experiments | best-effort | best-effort | best-effort | low priority |

Notes:

- SLA defaults to `catalog.tier` and can be overridden per dataset.
- L1 acceptance targets anchor in 7.5; L2/L3 baselines anchor in governance 6.7.
- Overrides require audit and rollback plans.
