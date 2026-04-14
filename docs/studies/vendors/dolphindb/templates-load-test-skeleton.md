---
Status: stable
Date: 2026-04-14
---

# Streaming Templates: Load Test Skeleton

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-08.10 Parameterized Load Test (Skeleton)

Placeholders: `ROW_COUNT`, `SYMBOLS`, `BATCH_SIZE`, `PRICE_MAX`, `SIZE_MAX`.

```text
def genTick(n, syms){
  t = table(n:0, `date`ts`sym`price`size, [DATE, TIMESTAMP, SYMBOL, DOUBLE, INT])
  t[`ts] = now() + 1..n
  t[`date] = date(t[`ts])
  t[`sym] = take(syms, n)
  t[`price] = rand(price_max, n)
  t[`size] = rand(size_max, n)
  return t
}

// Parameters
n = ROW_COUNT
syms = SYMBOLS
batch = BATCH_SIZE
price_max = PRICE_MAX
size_max = SIZE_MAX

pt = loadTable("dfs://md_tick", "tick")

for(i in 0..(n/batch-1)){
  pt.append!(genTick(batch, syms))
}
```