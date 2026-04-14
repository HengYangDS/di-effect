---
Status: stable
Date: 2026-04-14
---

# Core Templates: Batch/Stream Consistency Script

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-07.02 Batch/Stream Consistency Script (Skeleton)

```text
// Define factor function
def factor_calc(t){
  select ts, sym, avg(price) as f1, std(price) as f2 from t group by sym, ts
}

// Batch backfill
historical = loadTable("dfs://md_tick", "tick")
factor_hist = factor_calc(historical)

// Streaming processing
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