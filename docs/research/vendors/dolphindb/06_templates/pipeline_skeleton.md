# 08 Streaming Templates: Pipeline Skeleton

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-08.08 End-to-End Streaming Pipeline (Skeleton)

```text
// 1) Shared stream tables
share streamTable(1:0, `ts`sym`price`size, [TIMESTAMP, SYMBOL, DOUBLE, INT]) as tick_stream
bar_out = streamTable(1:0, `ts`sym`avg_px, [TIMESTAMP, SYMBOL, DOUBLE])

// 2) Create stream engine
// WINDOW_MS resolves from policy.metric.window.fast and converts to ms
engine = createTimeSeriesEngine(
  name="bar_1m",
  windowSize=WINDOW_MS,
  step=WINDOW_MS,
  metrics=<avg(price) as avg_px>,
  dummyTable=tick_stream,
  outputTable=bar_out,
  timeColumn=`ts,
  keyColumn=`sym
)

// 3) Subscribe input stream to engine
// subscribeTable(tableName=`tick_stream, actionName="bar_1m_sub", handler=engine, msgAsTable=true)

// 4) Persist output
// def persist_bar(t){ loadTable("dfs://md_bar", "bar").append!(t) }
// subscribeTable(tableName=`bar_out, actionName="bar_persist", handler=persist_bar, msgAsTable=true)
```
