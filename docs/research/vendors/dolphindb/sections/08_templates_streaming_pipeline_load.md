# 08 Streaming Templates: Pipeline and Load

## 8.6 End-to-End Streaming Pipeline (Skeleton)

```text
// 1) Shared stream tables
share streamTable(1:0, `ts`sym`price`size, [TIMESTAMP, SYMBOL, DOUBLE, INT]) as tick_stream
bar_out = streamTable(1:0, `ts`sym`avg_px, [TIMESTAMP, SYMBOL, DOUBLE])

// 2) Create stream engine
engine = createTimeSeriesEngine(
  name="bar_1m",
  windowSize=60000,
  step=60000,
  metrics=<avg(price) as avg_px>,
  dummyTable=tick_stream,
  outputTable=bar_out,
  timeColumn=`ts,
  keyColumn=`sym
)

// 3) Subscribe input stream -> engine
// subscribeTable(tableName=`tick_stream, actionName="bar_1m_sub", handler=engine, msgAsTable=true)

// 4) Persist output
// def persist_bar(t){ loadTable("dfs://md_bar", "bar").append!(t) }
// subscribeTable(tableName=`bar_out, actionName="bar_persist", handler=persist_bar, msgAsTable=true)
```

## 8.7 Query Templates (High-Frequency Scenarios)

```text
// 1) Asof join: align trades with quotes
select * from aj(trade, quote, `ts)

// 2) Rolling window aggregation
select sym, moving(avg, price, 60) as mavg_60 from tick

// 3) Partition-pruned query
select * from bar where date>=2025.01.01 and date<=2025.01.31 and sym in `A`B`C
```

## 8.8 Parameterized Load Test (Skeleton)

```text
def genTick(n, syms){
  t = table(n:0, `date`ts`sym`price`size, [DATE, TIMESTAMP, SYMBOL, DOUBLE, INT])
  t[`ts] = now() + 1..n
  t[`date] = date(t[`ts])
  t[`sym] = take(syms, n)
  t[`price] = rand(10.0, n)
  t[`size] = rand(100, n)
  return t
}

// Parameters
n = 1000000
syms = `A`B`C`D`E`F`G`H`I`J
batch = 200000

pt = loadTable("dfs://md_tick", "tick")

for(i in 0..(n/batch-1)){
  pt.append!(genTick(batch, syms))
}
```
