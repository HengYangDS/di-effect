# 07 Core Templates: Scripts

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
