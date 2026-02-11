# 08 Streaming Templates: Load Test Skeleton

## 8.10 Parameterized Load Test (Skeleton)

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
