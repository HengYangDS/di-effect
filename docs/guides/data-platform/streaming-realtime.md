# Data Platform - Streaming and Real-time

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Guides Index](../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](README.md#data-platform---overview)

## Contents

- [Scope and Principles](#scope-and-principles)
- [Minimal Contract](#minimal-contract)
- [Integration Patterns](#integration-patterns)
- [Quant Centralized Hot Path (5s SLA)](#quant-centralized-hot-path-5s-sla)
- [Adapter Deliverables (Minimum)](#adapter-deliverables-minimum)
- [Operational Guardrails](#operational-guardrails)
- [Hot Path Health Score and Data Map Sync](#hot-path-health-score-and-data-map-sync)
- [What This Guide Does Not Redesign](#what-this-guide-does-not-redesign)
- [Related Guides](#related-guides)

______________________________________________________________________

## Scope and Principles

> **Goal**: Support streaming pipelines without expanding core semantics.

Key takeaways:

- Event-driven execution uses existing `trigger.*`, `source.*`, `sink.*`, and `checkpoint.*`.
- Streaming is an adapter concern; core remains sync/async neutral.
- PIT + backfill remain the safety net for replay and correction.
- Streaming pipelines reuse the same Spec -> Plan -> Run substrate.

______________________________________________________________________

## Minimal Contract

> **Goal**: Keep streaming metadata consistent with batch contracts.

| Metadata key            | Purpose                   | Example                     |
| ----------------------- | ------------------------- | --------------------------- |
| `trigger.type`          | run trigger               | `event`                     |
| `trigger.source`        | event source              | `kafka`                     |
| `trigger.event`         | event identity            | `topic://orders`            |
| `checkpoint.store.type` | stream checkpoint backend | `redis`                     |
| `checkpoint.store.uri`  | checkpoint store URI      | `redis://checkpoint:6379/0` |
| `checkpoint.key`        | consumer checkpoint key   | `orders:offset`             |
| `obs.freshness_sla_s`   | latency SLO (seconds)     | `60`                        |
| `backfill.late_policy`  | late data handling        | `quarantine`                |

Notes:

- Keep offsets and watermarks in external stores.
- Redis store types include Redis-protocol engines (for example, Dragonfly); keep
  `checkpoint.store.type` as `redis` for portability.
- `trigger.*` is sufficient for event-driven orchestration.
- For Kafka sources, set `source.params` (bootstrap servers, topics) or `source.uri`.
- Policy keys follow the policy registry SSOT; see 02_01_METADATA_POLICY and Policy DSL - Metadata
  Keys.

______________________________________________________________________

## Integration Patterns

| Pattern                     | Description                                 | When to use                      |
| --------------------------- | ------------------------------------------- | -------------------------------- |
| CDC stream ingestion        | CDC -> stream processor -> sink             | near real-time sync              |
| Event-triggered pipelines   | events trigger batch-like steps             | lightweight event workflows      |
| Dual-path batch + streaming | stream for freshness, batch for correctness | strict consistency + low latency |

Minimal example (event-driven step):

```yaml
pipeline:
  metadata:
    trigger.type: event
    trigger.source: kafka
    trigger.event: topic://orders
    obs.freshness_sla_s: 60
steps:
  - name: ingest_orders
    metadata:
      source.type: kafka
      source.params:
        bootstrap_servers: localhost:9092
        topics: [orders]
      checkpoint.store.type: redis
      checkpoint.store.uri: redis://localhost:6379/0
      checkpoint.key: orders:offset
```

______________________________________________________________________

## Quant Centralized Hot Path (5s SLA)

> **Goal**: Deliver centralized (non-colo) tick/quote/snapshot + minute bars within 5 seconds
> end-to-end.

This section assumes colo ultra-low latency is handled by a separate L0 system; the platform
described here is the centralized backhaul and distribution layer for quant research, trading, risk,
and data services.

### Hot/Cold Path Split

| Layer     | SLA target | Scope                     | Examples                                                | Notes                                    |
| --------- | ---------- | ------------------------- | ------------------------------------------------------- | ---------------------------------------- |
| L0 (colo) | sub-second | exchange proximity        | raw feeds, order book                                   | separate system; only backhaul to center |
| L1 (hot)  | \<=5s      | centralized critical path | tick/quote/snapshot, minute bars                        | strict budget, minimal checks            |
| L2 (warm) | 1-5 min    | intraday enrich           | news, analyst, supply/industry, virtual position adjust | may patch hot outputs                    |
| L3 (cold) | T+0/T+1    | batch & audits            | fundamentals, corp actions, ST/halts, daily factors     | full quality + PIT finalize              |

### Hot Path Flow (\<=5s)

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Ingest["Ingest"] --> Normalize["Normalize"] --> Dedupe["Dedupe"] --> Window["Stream window"] --> Base["Minute base v0"] --> Publish["Publish"] --> Patch["Patch v1+"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Ingest,Normalize,Dedupe,Window,Base,Publish,Patch step
```

Key notes:

- Ingest supports MySQL CDC, FTP, object storage, API, MDL intraday transfer, and colo backhaul.
- Normalize is limited to schema map + type cast + time alignment (event_time/ingest_time).
- Dedupe uses event_id/sequence to avoid replays.
- Minute bars publish v0 within 5s; late events go to patch tables.

### Minute Bar Publish + Patch

- 1-minute tumbling window, watermark default 2 seconds (configurable).
- Finalize v0 at minute end + watermark; publish within 5 seconds.
- Late events write to patch table with monotonic patch_version.
- Consumers read base + latest patch (v0 + v1+), cold path can mark final.
- PIT semantics remain append-only with valid_from/valid_to for replay.

### Hot Path Metadata (Minimum)

Use the standard streaming contract keys and fix the SLA:

| Metadata key            | Value (L1 hot path)  | Notes                                      |
| ----------------------- | -------------------- | ------------------------------------------ |
| `obs.freshness_sla_s`   | `5`                  | end-to-end target for tick/snapshot/minute |
| `trigger.type`          | `event`              | event-driven execution                     |
| `trigger.source`        | `kafka` (or `redis`) | depends on upstream transport              |
| `checkpoint.store.type` | `redis`              | offsets + watermarks                       |
| `backfill.late_policy`  | `patch`              | late data generates patch rows             |

### DolphinDB Table Templates (Hot Path)

Tick/snapshot ODS (PIT fields included):

```text
tick_ods: symbol, event_time, seq, price, size, side, exch,
          ingest_time, source, tenant_id, dataset_id, schema_version,
          valid_from, valid_to, is_current

snapshot_ods: symbol, event_time, bid_px1, bid_sz1, ask_px1, ask_sz1,
              last_px, last_sz, volume, turnover, ingest_time, source,
              tenant_id, dataset_id, schema_version, valid_from, valid_to, is_current
```

Minute bars (base + patch):

```text
minute_base: symbol, minute_ts, open, high, low, close, vwap, volume,
             turnover, trade_count, event_count, watermark, patch_version,
             quality_status, ingest_time

minute_patch: symbol, minute_ts, patch_version, open, high, low, close, vwap,
              volume, turnover, trade_count, event_count, patch_reason, patch_time
```

Partitioning guidance:

- Range by trading_date, hash/value by symbol.
- Stream tables for ingest, DFS tables for persistence.
- Append-only writes; cold path handles reconciliation.

### DolphinDB DDL Sketch (Hot Path)

```text
dbDate = database("", RANGE, 2020.01.01..2030.12.31)
dbSym = database("", HASH, [SYMBOL, 1024])
dbHot = database("dfs://market_hot", COMPO, [dbDate, dbSym])

tick_ods = table(1:0,
  `symbol`event_time`seq`price`size`side`exch`ingest_time`source`tenant_id`dataset_id`schema_version`valid_from`valid_to`is_current,
  [SYMBOL,TIMESTAMP,LONG,DOUBLE,LONG,CHAR,SYMBOL,TIMESTAMP,SYMBOL,SYMBOL,SYMBOL,SYMBOL,TIMESTAMP,TIMESTAMP,BOOL]
)
dbHot.createPartitionedTable(tick_ods, "tick_ods", `event_time`symbol)

minute_base = table(1:0,
  `symbol`minute_ts`open`high`low`close`vwap`volume`turnover`trade_count`event_count`watermark`patch_version`quality_status`ingest_time,
  [SYMBOL,TIMESTAMP,DOUBLE,DOUBLE,DOUBLE,DOUBLE,DOUBLE,LONG,DOUBLE,LONG,LONG,INT,INT,SYMBOL,TIMESTAMP]
)
dbHot.createPartitionedTable(minute_base, "minute_base", `minute_ts`symbol)
```

### Patch Merge View (Minute Bars)

```text
patch_latest = select last(patch_version) as patch_version,
  last(open) as open, last(high) as high, last(low) as low, last(close) as close,
  last(vwap) as vwap, last(volume) as volume, last(turnover) as turnover,
  last(trade_count) as trade_count, last(event_count) as event_count
from loadTable("dfs://market_hot", "minute_patch")
context by symbol, minute_ts order by patch_version

minute_rt = select
  b.symbol, b.minute_ts,
  iif(isNull(p.open), b.open, p.open) as open,
  iif(isNull(p.high), b.high, p.high) as high,
  iif(isNull(p.low), b.low, p.low) as low,
  iif(isNull(p.close), b.close, p.close) as close,
  iif(isNull(p.vwap), b.vwap, p.vwap) as vwap,
  iif(isNull(p.volume), b.volume, p.volume) as volume,
  iif(isNull(p.turnover), b.turnover, p.turnover) as turnover,
  iif(isNull(p.trade_count), b.trade_count, p.trade_count) as trade_count,
  iif(isNull(p.event_count), b.event_count, p.event_count) as event_count,
  iif(isNull(p.patch_version), b.patch_version, p.patch_version) as patch_version,
  b.watermark, b.quality_status, b.ingest_time
from loadTable("dfs://market_hot", "minute_base") b
left join patch_latest p
on b.symbol = p.symbol and b.minute_ts = p.minute_ts
```

### Scheduler Responsibilities (Dagster vs Airflow)

| Scheduler | Primary duties                                              | Trigger                 |
| --------- | ----------------------------------------------------------- | ----------------------- |
| Dagster   | hot path streaming assets, minute aggregation, SLA monitors | event or 1s micro-batch |
| Airflow   | nightly reconcile, PIT fix, governance exports, backfill    | time (T+0/T+1)          |

Reference skeletons:

- Airflow:
  [tools/airflow/dags/hot_path_reconcile_dag.py](../../../tools/airflow/dags/hot_path_reconcile_dag.py)
  (nightly reconcile/backfill)
- Dagster: [tools/dagster/flows/repo.py](../../../tools/dagster/flows/repo.py) (hot path
  streaming assets)

### SLA Budget + Degradation

Budget split (example):

- ingest \<= 1s
- normalize + dedupe \<= 1s
- aggregate + write \<= 2s
- publish \<= 1s

Degradation strategy:

- Drop heavy metrics from hot path when lag > 5s.
- Increase watermark temporarily to avoid stalls.
- Defer full quality checks to cold path.

Operational detail:
[Data Platform - Operations Runbook - Hot Path SLA
(5s)](operations.md#data-platform---operations-runbook---hot-path-sla-5s).

______________________________________________________________________

## Hot Path Health Score and Data Map Sync

> **Goal**: Publish a single health score and status into the data map for hot path datasets.

Key takeaways:

- Health is derived from runbook signals; do not add new policy keys.
- Update data map snapshots on incidents, degradations, and daily close.
- Keep time-series in monitoring; data map stores the latest snapshot only.

Minimum inputs:

- `hot.e2e_latency_ms` p99
- `hot.minute_publish_delay_ms` p99
- `patch.backlog_rows`
- `quality.pass` and `quality.error_rate`
- `lineage.coverage_pct` or `completeness_pct`

Suggested sync flow:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
  Monitoring["Monitoring"] --> Score["Health score"] --> Snapshot["Data map snapshot"]
  classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
  class Monitoring,Score,Snapshot step
```

Minimal snapshot payload (example):

```json
{
  "id": "ds://market/minute_rt",
  "tier": "gold",
  "health_score": 92,
  "health_status": "green",
  "hot_e2e_latency_p99_ms": 3800,
  "minute_publish_delay_p99_ms": 4200,
  "patch_backlog_rows": 12000,
  "backlog_limit_rows": 100000,
  "freshness_sla_s": 5,
  "last_degradation_step": "watermark_increase",
  "last_backfill_window": "2026-02-10T03:00:00Z/2026-02-10T03:10:00Z"
}
```

Notes:

- `backlog_limit_rows` is a catalog/data map config value, not a policy key.
- Health scoring rules live in the runbook; see
  [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](operations.md#data-platform---operations-runbook---hot-path-sla-5s).
- For snapshot fields, see
  [Data Map Health Extension (Optional)](appendix.md#data-map-health-extension-optional).

______________________________________________________________________

## Adapter Deliverables (Minimum)

> **Goal**: Make streaming integrations operational with minimal artifacts.

| Deliverable       | Description                    | Verification signal   |
| ----------------- | ------------------------------ | --------------------- |
| Source connector  | stream source connector + auth | offsets advance       |
| Checkpoint store  | offset/watermark persistence   | checkpoint resumes    |
| Lineage + catalog | dataset ids + lineage emit     | lineage graph updates |
| Latency metrics   | freshness + lag signals        | SLO dashboard green   |
| Backpressure      | batch size vs capacity ratio   | backpressure ratio OK |
| PIT fallback      | backfill path for correctness  | replay succeeds       |

Helper APIs:

- `di_effect_data.streaming.read_kafka_source`: micro-batch read using `source.params` +
  `source.uri`.
- `di_effect_data.streaming.register_kafka_io`: register Kafka source in `IOManager`.
- `di_effect_data.streaming.kafka_source_step`: low-code step spec builder for Kafka ingestion.

______________________________________________________________________

## Operational Guardrails

- Enforce idempotency for streaming sinks.
- Always emit lineage and quality signals.
- Keep a PIT backfill path for correctness recovery.
- Define retry budgets to avoid backpressure cascades.
- Track `stream.backpressure_ratio` and alert when sustained > 1.0.

______________________________________________________________________

## Evidence Bundle

- Example file: [`examples/advanced_production/streaming.py`](../../../examples/advanced_production/streaming.py)
- Smoke test:
  [`tests/integration/data_platform/test_data_platform_examples.py::test_stage3_streaming_example`](../../../tests/integration/data_platform/test_data_platform_examples.py)
- Optional: set `DI_EFFECT_IT_KAFKA_BOOTSTRAP` to read real Kafka events; otherwise sample events
  are used.

______________________________________________________________________

## What This Guide Does Not Redesign

- Stream processors, broker semantics, or delivery guarantees.
- Vendor-specific ingestion APIs or consumer SDKs.

______________________________________________________________________

## Related Guides

- [Data Platform - Quant Blueprint (Centralized, Non-Colo)](quant-platform-blueprint.md) - quant
  platform blueprint
  (centralized, non-colo)

- [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](operations.md#data-platform---operations-runbook---hot-path-sla-5s)

  - hot path
    SLA runbook
