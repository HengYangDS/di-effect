# 14 Scale and SLA: Budget and Gates

## 14.1 L1 SLA Budget Breakdown (Template)

| Stage | Budget (P99) | Primary signal | Notes |
| --- | --- | --- | --- |
| Ingest/Backhaul | budget share `policy.sla.l1.budget.ingest_pct` of L1 baseline | `ingest_lag_ms` | includes centralized backhaul and decode |
| Normalize/Dedupe | budget share `policy.sla.l1.budget.normalize_pct` of L1 baseline | `normalize_ms` | field mapping and dedup only |
| Aggregate/Write | budget share `policy.sla.l1.budget.aggregate_pct` of L1 baseline | `write_ms` | minute_base writes |
| Publish | budget share `policy.sla.l1.budget.publish_pct` of L1 baseline | `publish_ms` | push to subscribers |
| Total | full L1 baseline | `e2e_latency_ms` | L1 end-to-end target (see 7.5) |

Notes:

- Budget must hold during peak trading and volatility.
- Budget shares sum to the full L1 baseline.
- Convert budget shares to absolute values using the L1 baseline in 7.5.
- Watermark tuning is for short-term relief, not a steady state.

## 14.3 Go/No-Go Gates (Recommended)

- Use the acceptance thresholds in 7.5 for L1 latency, patch backlog, PIT diff, and RTO.
- Ops and security audits pass with runbooks finalized.
