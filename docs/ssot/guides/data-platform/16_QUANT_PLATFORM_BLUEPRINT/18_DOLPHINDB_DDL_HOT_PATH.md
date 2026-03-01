# DolphinDB DDL (Hot Path)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Quant Blueprint (Centralized,
  Non-Colo)](../16_QUANT_PLATFORM_BLUEPRINT.md)

> **Goal**: Provide a consistent hot path schema baseline.

DDL sketch (example, adjust partitioning and column sets as needed):

```text
dbDate = database("", RANGE, 2020.01.01..2030.12.31)
dbSym = database("", HASH, [SYMBOL, 1024])
dbHot = database("dfs://market_hot", COMPO, [dbDate, dbSym])
dbMeta = database("dfs://meta", HASH, [STRING, 16])

tick_schema = table(1:0,
  `symbol`event_time`seq`event_id`price`size`side`exch`ingest_time`source`tenant_id`dataset_id`schema_version`valid_from`valid_to`is_current,
  [SYMBOL, TIMESTAMP, LONG, STRING, DOUBLE, LONG, CHAR, SYMBOL, TIMESTAMP, SYMBOL, SYMBOL, SYMBOL, SYMBOL, TIMESTAMP, TIMESTAMP, BOOL]
)
dbHot.createPartitionedTable(tick_schema, `tick_ods, `event_time`symbol)

quote_schema = table(1:0,
  `symbol`event_time`bid_px1`bid_sz1`ask_px1`ask_sz1`bid_cnt1`ask_cnt1`ingest_time`source`tenant_id`dataset_id`schema_version`valid_from`valid_to`is_current,
  [SYMBOL, TIMESTAMP, DOUBLE, LONG, DOUBLE, LONG, INT, INT, TIMESTAMP, SYMBOL, SYMBOL, SYMBOL, SYMBOL, TIMESTAMP, TIMESTAMP, BOOL]
)
dbHot.createPartitionedTable(quote_schema, `quote_ods, `event_time`symbol)

snapshot_schema = table(1:0,
  `symbol`event_time`bid_px1`bid_sz1`ask_px1`ask_sz1`last_px`last_sz`volume`turnover`ingest_time`source`tenant_id`dataset_id`schema_version`valid_from`valid_to`is_current,
  [SYMBOL, TIMESTAMP, DOUBLE, LONG, DOUBLE, LONG, DOUBLE, LONG, LONG, DOUBLE, TIMESTAMP, SYMBOL, SYMBOL, SYMBOL, SYMBOL, TIMESTAMP, TIMESTAMP, BOOL]
)
dbHot.createPartitionedTable(snapshot_schema, `snapshot_ods, `event_time`symbol)

minute_base_schema = table(1:0,
  `symbol`minute_ts`open`high`low`close`vwap`volume`turnover`trade_count`event_count`watermark`patch_version`quality_status`tenant_id`dataset_id`ingest_time,
  [SYMBOL, TIMESTAMP, DOUBLE, DOUBLE, DOUBLE, DOUBLE, DOUBLE, LONG, DOUBLE, LONG, LONG, INT, INT, SYMBOL, SYMBOL, TIMESTAMP]
)
dbHot.createPartitionedTable(minute_base_schema, `minute_base, `minute_ts`symbol)

minute_patch_schema = table(1:0,
  `symbol`minute_ts`patch_version`open`high`low`close`vwap`volume`turnover`trade_count`event_count`patch_reason`tenant_id`dataset_id`patch_time,
  [SYMBOL, TIMESTAMP, INT, DOUBLE, DOUBLE, DOUBLE, DOUBLE, DOUBLE, LONG, DOUBLE, LONG, LONG, SYMBOL, SYMBOL, SYMBOL, TIMESTAMP]
)
dbHot.createPartitionedTable(minute_patch_schema, `minute_patch, `minute_ts`symbol)

hot_watermark_schema = table(1:0,
  `job`watermark_ts`event_lag_ms`ingest_lag_ms`updated_at,
  [STRING, TIMESTAMP, LONG, LONG, TIMESTAMP]
)
dbMeta.createPartitionedTable(hot_watermark_schema, `hot_watermark, `job)
```

Notes:

- For high-cardinality tenant IDs, use STRING instead of SYMBOL.
- Keep tick data retention shorter; archive to object storage after PIT reconcile.
- Patch tables are append-only; do not rewrite hot data.
