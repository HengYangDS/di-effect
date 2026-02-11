# 14 Scale and SLA

## 14.1 L1 SLA Budget Breakdown (Template)

| Stage | Budget (P99) | Primary signal | Notes |
| --- | --- | --- | --- |
| Ingest/Backhaul | <= 30% of L1 baseline | `ingest_lag_ms` | includes centralized backhaul and decode |
| Normalize/Dedupe | <= 15% of L1 baseline | `normalize_ms` | field mapping and dedup only |
| Aggregate/Write | <= 40% of L1 baseline | `write_ms` | minute_base writes |
| Publish | <= 15% of L1 baseline | `publish_ms` | push to subscribers |
| Total | 100% of L1 baseline | `e2e_latency_ms` | L1 end-to-end target (see 7.5) |

Notes:

- Budget must hold during peak trading and volatility.
- Percentages sum to the full L1 baseline budget.
- Convert percentages to absolute values using the L1 baseline in 7.5.
- Watermark tuning is for short-term relief, not a steady state.

## 14.2 Scale Assumptions (200 -> 1000 Datasets)

| Dimension | 200 | 1000 | Key action |
| --- | --- | --- | --- |
| Metadata | semi-manual | automated sync | data map automation |
| Partition strategy | per dataset | unified templates | enforce templates |
| Compute concurrency | single pool | multi-pool isolation | L1/L2/L3 separate pools |
| Cost control | manual review | automatic thresholds | budget alerts |

Notes:

- Dataset tiering and owner binding must complete before scale.
- Metadata and lineage must scale together to preserve maintainability.

## 14.3 Go/No-Go Gates (Recommended)

- Use the acceptance thresholds in 7.5 for L1 latency, patch backlog, PIT diff, and RTO.
- Ops and security audits pass with runbooks finalized.

## 14.4 Data Cost Optimization and Hot/Cold Tiering

- Tier by access frequency and SLA.
- Keep high-value features hot; move historical raw data cold.
- Use aggregation and downsampling to reduce storage cost.

## 14.5 Multi-Market and Multi-Timezone Rules

- Normalize event_time and ingest_time.
- Store original timezone metadata.
- Serve standardized timezone in outputs.

## 14.6 DR and Active-Active Strategy (Concept)

- Single writer, multiple readers to avoid conflicts.
- Replicate critical tables across primary/secondary or clusters.
- DR drills are part of routine ops.

## 14.7 Error Budget and SLA Governance

- Track monthly SLA compliance and error budget burn.
- Trigger throttling or degradation when budgets are exceeded.
- Use error budgets to prioritize performance work.

## 14.8 Automated Operations and Governance

- Auto health checks and alerts for critical jobs.
- Standardized patch/backfill workflows.
- Unified metrics and cost on governance dashboards.

## 14.9 Multi-Asset Model Extensions (Recommended)

### Equity and ETF

- `sym`, `exch`, `lot_size`, `sector`, `board`.
- Corporate actions and adjusted price fields managed separately.

### Futures

- `contract`, `expiry`, `multiplier`, `margin_rate`.
- Main/next contract roll rules managed separately.

### Options

- `underlying`, `strike`, `expiry`, `option_type`, `multiplier`.
- Vol surface and Greeks in dedicated risk tables.

### FX and rates

- `ccy_pair`, `tenor`, `curve_id`.
- Curves and discount factors managed centrally.

### Bonds

- `issuer`, `coupon`, `maturity`, `day_count`.
- Valuation curves and cash flow tables separated.

### Example DDL snippets

```text
// equity_ref
db = database("dfs://equity_ref", HASH, [100])
schema = table(1:0, `sym`exch`lot_size`sector`board, [SYMBOL, SYMBOL, INT, SYMBOL, SYMBOL])
pt = db.createPartitionedTable(schema, "equity_ref", `sym)

// futures_ref
db = database("dfs://futures_ref", HASH, [100])
schema = table(1:0, `contract`underlying`expiry`multiplier`margin_rate, [SYMBOL, SYMBOL, DATE, DOUBLE, DOUBLE])
pt = db.createPartitionedTable(schema, "futures_ref", `contract)

// options_ref
db = database("dfs://options_ref", HASH, [100])
schema = table(1:0, `option_id`underlying`strike`expiry`option_type`multiplier, [SYMBOL, SYMBOL, DOUBLE, DATE, SYMBOL, DOUBLE])
pt = db.createPartitionedTable(schema, "options_ref", `option_id)

// fx_ref
db = database("dfs://fx_ref", HASH, [50])
schema = table(1:0, `ccy_pair`tenor`curve_id, [SYMBOL, SYMBOL, SYMBOL])
pt = db.createPartitionedTable(schema, "fx_ref", `ccy_pair)

// bond_ref
db = database("dfs://bond_ref", HASH, [100])
schema = table(1:0, `bond_id`issuer`coupon`maturity`day_count, [SYMBOL, SYMBOL, DOUBLE, DATE, SYMBOL])
pt = db.createPartitionedTable(schema, "bond_ref", `bond_id)
```

## 14.10 TSDB/OLAP Index and Sort Strategy

- TSDB: high ingest + time-series queries; prefer `sym+ts` sortKey.
- OLAP: wide analytics and batch aggregation; avoid frequent small writes.
- Queries must include partition keys for pruning.
- Avoid high-cardinality sort keys that hurt ingest.

## 14.11 Late/Out-of-Order Data Handling

- Use `acceptedDelay` and window parameters for short disorder.
- Route beyond-window records into patch paths.
- Watermark is a temporary buffer, not a steady-state tool.

## 14.12 Multi-Environment Config and Release

- Separate Dev/Staging/Prod environments.
- Regression validation on config changes.
- Compare key query and stream latencies pre/post release.
