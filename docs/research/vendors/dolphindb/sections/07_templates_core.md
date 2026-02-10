# 07 Core Templates

## 7.1 DDL Templates (Quant Platform)

- Note: `date` is the partition column; set `date = date(ts)` before write.
- Note: choose engine per workload (OLAP/TSDB/PKEY/IMOLTP/VectorDB/TextDB).

### Tick table (TSDB)

```text
// database: dfs://md_tick
// partition: VALUE(date) + HASH(sym)
db = database("dfs://md_tick", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`price`size`side`exch`seq,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, INT, SYMBOL, SYMBOL, LONG]
)

pt = db.createPartitionedTable(schema, "tick", `date`sym)
```

### Bar table (TSDB/OLAP)

```text
// database: dfs://md_bar
db = database("dfs://md_bar", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`open`high`low`close`volume`vwap,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, DOUBLE, DOUBLE, DOUBLE, LONG, DOUBLE]
)

pt = db.createPartitionedTable(schema, "bar", `date`sym)
```

### Order book snapshot (TSDB)

```text
// database: dfs://md_book
db = database("dfs://md_book", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`bid_px`bid_sz`ask_px`ask_sz,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE[], INT[], DOUBLE[], INT[]]
)

pt = db.createPartitionedTable(schema, "book", `date`sym)
```

### Dimension table (PKEY/OLAP)

```text
// database: dfs://ref
// engine: PKEY (if frequent updates)
db = database("dfs://ref", HASH, [100])

schema = table(
  1:0,
  `sym`exch`asset_class`tick_size`multiplier,
  [SYMBOL, SYMBOL, SYMBOL, DOUBLE, DOUBLE]
)

pt = db.createPartitionedTable(schema, "instrument", `sym)
```

### Factor table (OLAP)

```text
// database: dfs://factor
db = database("dfs://factor", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`factor_1`factor_2`meta,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, DOUBLE, STRING]
)

pt = db.createPartitionedTable(schema, "factor", `date`sym)
```

## 7.2 Batch/Stream Consistency Script (Skeleton)

```text
// 1) Define factor function
def factor_calc(t){
  select ts, sym, avg(price) as f1, std(price) as f2 from t group by sym, ts
}

// 2) Batch backfill
historical = loadTable("dfs://md_tick", "tick")
factor_hist = factor_calc(historical)

// 3) Streaming processing
dummy = table(1:0, `ts`sym`price`size, [TIMESTAMP, SYMBOL, DOUBLE, INT])
output = streamTable(1:0, `ts`sym`f1`f2, [TIMESTAMP, SYMBOL, DOUBLE, DOUBLE])

engine = createReactiveStateEngine(
  name="factor_engine",
  metrics=<factor_calc>,
  dummyTable=dummy,
  outputTable=output,
  keyColumn=`sym
)
```

## 7.3 Load Test Script (Skeleton)

```text
// Write load test
data = table(
  1000000:0,
  `date`ts`sym`price`size,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, INT]
)
data[`ts] = now() + 1..1000000
data[`date] = date(data[`ts])
data[`sym] = take(`A`B`C`D, 1000000)
data[`price] = rand(10.0, 1000000)
data[`size] = rand(100, 1000000)
pt = loadTable("dfs://md_tick", "tick")
pt.append!(data)

// Query load test
select avg(price) from pt where sym=`A and ts >= now()-60000
```

## 7.4 5s SLA Implementation Checklist (Centralized, non-colo)

### Data path and table strategy

- Separate tick/snapshot/minute tables; append to minute_base + minute_patch and expose a merged view.
- Normalize event_time/ingest_time with strict window and watermark control.
- Low-latency engine for L1 hot path; unified batch/stream for L2/L3 corrections.

### Resources and isolation

- Dedicated compute and write paths for hot path; avoid contention with research/backfills.
- Compute nodes for high concurrency; data nodes protect ingest and storage.
- HA for critical stream tables and resilient subscriptions.

### Monitoring and health snapshots

- Track p99 end-to-end latency, publish_delay, backlog, watermark lag.
- Data map shows latest health score and status; time series stay in monitoring.
- Quality and patch status must be traceable and auditable.

### POC acceptance gates

- L1: tick/snapshot/minute end-to-end P99 <= 5s.
- L2: incremental enrich available in 5-15 minutes; delayed data patched.
- L3: PIT archive and replay consistency validated by sampling.

## 7.5 POC Acceptance Template (Quantified Metrics)

### Performance and latency

| Metric | Target | Notes |
| --- | --- | --- |
| Tick/snapshot/minute E2E P99 | <= 5s | event_time -> publish |
| Tick/snapshot/minute E2E P95 | <= 2s | core trading hours |
| Minute publish_delay P99 | <= 5s | minute_end -> publish |
| Patch backlog | <= 100k rows (gold) | aligned with L1 threshold |
| Watermark lag P99 | <= 2s | default watermark | 

### Throughput and mixed workload

| Metric | Target | Notes |
| --- | --- | --- |
| Tick ingest throughput | peak target | baseline to business peak |
| Snapshot ingest throughput | peak target | same baseline |
| Research concurrency | no impact on L1 P99 | isolation proof |

### Correctness and governance

| Metric | Target | Notes |
| --- | --- | --- |
| PIT reconciliation diff | <= 0.5% | sampled windows |
| quality.pass | true | critical checks |
| lineage coverage | >= 0.95 | gold data |
| audit events | complete | runtime/degrade/patch |

### Availability and recovery

| Metric | Target | Notes |
| --- | --- | --- |
| Availability | >= 99.9% | trading hours |
| HA failover | <= 60s | controller + stream table |
| Backfill runtime | <= 30 min | typical 1h window |

### Deliverables

- SLA dashboards + raw monitoring exports.
- Patch/backfill logs and reconciliation reports.
- Data map snapshot (health fields).
- Isolation and concurrency test report.

## 7.6 POC Test Scenario Matrix

### Coverage matrix

| Scenario | Datasets | Load | Key validation |
| --- | --- | --- | --- |
| L1 hot path | tick/snapshot/minute | peak ingest + realtime agg | P99 <= 5s, watermark lag |
| L2 incremental enrich | news/analyst | 1-5 min cadence | patch consistency |
| L3 PIT archive | fundamentals/daily | nightly backfills | PIT diff |
| Mixed workload | L1 + research | concurrent queries | L1 latency stability |

### Failure and degradation tests

- Upstream delay: 1-3 minute delay to validate patch and degrade logic.
- Node restarts: data/compute node restart with recovery timing.
- Resource contention: batch query stress to verify L1 protection.

## 7.7 Source Onboarding Mapping (Current Environment)

| Upstream source | Recommended ingest | DolphinDB capability | Notes |
| --- | --- | --- | --- |
| MySQL sync | CDC + batch ingest | MySQL plugin / ETL | validate CDC latency and idempotency |
| FTP files | batch ingest | `loadTextEx` | partition files to avoid large single files |
| Object storage | batch ingest | S3/OSS plugin + `loadTextEx` | good for cold replays |
| API fetch | external collector -> ingest | Python/Java API | normalize event_time/ingest_time |
| MDL intraday | streaming ingest | stream table + engines | focus on P99 latency/backpressure |
| Colo backhaul | streaming ingest | stream table + subscription | requires stable backhaul |
| Local files | batch ingest | `loadText`/`ploadText` | fast PoC validation |

## 7.8 POC Execution Cadence

### 2-4 week cadence

- Week 1: cluster deployment, baseline schemas, sample ingest.
- Week 2: L1 hot path PoC (tick -> minute_base -> patch -> publish).
- Week 3: L2/L3 enrich + PIT reconciliation with replay.
- Week 4: mixed workload tests + HA drills + final report.

### Exit criteria

- L1 P99 <= 5s and patch backlog controlled.
- PIT diff within threshold and replay is repeatable.
- Isolation and recovery meet targets.
