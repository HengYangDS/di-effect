# 07 Core Templates: Load Test Script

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
