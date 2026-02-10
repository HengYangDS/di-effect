# 08 Templates Streaming And Quality

## 48. 扩展 DDL 模板（交易、订单、持仓）

### 48.1 成交表（TSDB）

```text
// database: dfs://trade
db = database("dfs://trade", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`trade_id`price`qty`side`venue,
  [DATE, TIMESTAMP, SYMBOL, LONG, DOUBLE, LONG, SYMBOL, SYMBOL]
)

pt = db.createPartitionedTable(schema, "trade", `date`sym)
```

### 48.2 订单流表（TSDB）

```text
// database: dfs://order
db = database("dfs://order", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`order_id`price`qty`side`status`action,
  [DATE, TIMESTAMP, SYMBOL, LONG, DOUBLE, LONG, SYMBOL, SYMBOL, SYMBOL]
)

pt = db.createPartitionedTable(schema, "order", `date`sym)
```

### 48.3 持仓表（PKEY 或 OLAP）

```text
// database: dfs://position
// engine: PKEY (if frequent updates)
db = database("dfs://position", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 50])

schema = table(
  1:0,
  `date`ts`account`sym`qty`avg_cost`pnl,
  [DATE, TIMESTAMP, SYMBOL, SYMBOL, LONG, DOUBLE, DOUBLE]
)

pt = db.createPartitionedTable(schema, "position", `date`account)
```

---


## 49. 流引擎配置样例（按官方语法）

### 49.1 Time-Series Engine（窗口聚合）

```text
dummy = table(1:0, `ts`sym`price, [TIMESTAMP, SYMBOL, DOUBLE])
output = streamTable(1:0, `ts`sym`avg_px, [TIMESTAMP, SYMBOL, DOUBLE])

engine = createTimeSeriesEngine(
  name="bar_1m",
  windowSize=60000,
  step=60000,
  metrics=<avg(price) as avg_px>,
  dummyTable=dummy,
  outputTable=output,
  timeColumn=`ts,
  keyColumn=`sym
)
```

### 49.2 Cross-Sectional Engine（最新快照）

```text
dummy = table(1:0, `ts`sym`price, [TIMESTAMP, SYMBOL, DOUBLE])
output = streamTable(1:0, `ts`index_px, [TIMESTAMP, DOUBLE])

engine = createCrossSectionalEngine(
  name="index_calc",
  metrics=<avg(price) as index_px>,
  dummyTable=dummy,
  outputTable=output,
  keyColumn=`sym
)
```

### 49.3 Asof Join Engine（成交对齐报价）

```text
left = streamTable(1:0, `sym`ts`price`qty, [SYMBOL, TIMESTAMP, DOUBLE, INT])
right = streamTable(1:0, `sym`ts`bid`ask, [SYMBOL, TIMESTAMP, DOUBLE, DOUBLE])
output = streamTable(1:0, `sym`ts`price`bid`ask, [SYMBOL, TIMESTAMP, DOUBLE, DOUBLE, DOUBLE])

engine = createAsofJoinEngine(
  name="trade_quote_aj",
  leftTable=left,
  rightTable=right,
  outputTable=output,
  metrics=<price,bid,ask>,
  matchingColumn=`sym,
  timeColumn=`ts
)
```

---


## 50. Streaming SQL 与 CEP 模板

### 50.1 Streaming SQL

```text
share streamTable(1:0, `ts`sym`price`qty, [TIMESTAMP, SYMBOL, DOUBLE, INT]) as trades

queryId = registerStreamingSQL(
  "trade_avg",
  "select sym, avg(price) as avg_px from trades group by sym"
)
```

### 50.2 CEP（事件模式）

```text
share streamTable(1:0, `ts`etype`sym`price`qty, [TIMESTAMP, SYMBOL, SYMBOL, DOUBLE, INT]) as events
// CEP 规则与引擎配置按官方 CEP 文档设置
```

---


## 51. 数据质量校验模板

```text
// 空值检查
select count(*) as null_ts from tick where isNull(ts)

// 去重校验
select sym, ts, count(*) as c from tick group by sym, ts having c > 1

// 主键一致性
select sym from trade where sym not in (select sym from instrument)
```

### 51.1 质量检查项（模板）

| 检查项 | 说明 | 失败处理 |
| --- | --- | --- |
| schema/version | 字段一致性与版本匹配 | 阻断发布 |
| row_count | 关键表行数波动 | 进入隔离区 |
| null_ratio | 关键字段空值比例 | 告警或阻断 |
| key_uniqueness | 主键/组合键唯一性 | 阻断发布 |
| time_order | 时间序列单调性 | 触发回放 |
| pit_gap | PIT 缺口检查 | 冻结 + 回补 |

Notes:

- Gold 数据集默认严格模式，Silver/Bronze 可降级为告警。
- 检查结果应同步到 data map 健康快照。

---


## 52. 扩展 DDL 模板（资金、公司行动、风险、NAV、信号）

### 52.1 资金流水（PKEY/OLAP）

```text
// database: dfs://cash
// engine: PKEY (if frequent updates)
db = database("dfs://cash", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 50])

schema = table(
  1:0,
  `date`ts`account`currency`amount`type`ref_id`balance,
  [DATE, TIMESTAMP, SYMBOL, SYMBOL, DOUBLE, SYMBOL, STRING, DOUBLE]
)

pt = db.createPartitionedTable(schema, "cash_ledger", `date`account)
```

### 52.2 公司行动（OLAP）

```text
// database: dfs://corp_action
db = database("dfs://corp_action", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 50])

schema = table(
  1:0,
  `date`sym`action_type`ratio`cash_div`ex_date`pay_date,
  [DATE, SYMBOL, SYMBOL, DOUBLE, DOUBLE, DATE, DATE]
)

pt = db.createPartitionedTable(schema, "corp_action", `date`sym)
```

### 52.3 风险指标（OLAP）

```text
// database: dfs://risk
db = database("dfs://risk", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 50])

schema = table(
  1:0,
  `date`ts`portfolio`var`cvar`beta`delta`gamma`vega,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, DOUBLE, DOUBLE, DOUBLE, DOUBLE, DOUBLE]
)

pt = db.createPartitionedTable(schema, "risk_metrics", `date`portfolio)
```

### 52.4 NAV 与绩效（OLAP）

```text
// database: dfs://nav
db = database("dfs://nav", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 50])

schema = table(
  1:0,
  `date`portfolio`nav`pnl`ret`drawdown,
  [DATE, SYMBOL, DOUBLE, DOUBLE, DOUBLE, DOUBLE]
)

pt = db.createPartitionedTable(schema, "nav", `date`portfolio)
```

### 52.5 策略信号（OLAP/TSDB）

```text
// database: dfs://signal
db = database("dfs://signal", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`signal`value`confidence`horizon,
  [DATE, TIMESTAMP, SYMBOL, SYMBOL, DOUBLE, DOUBLE, INT]
)

pt = db.createPartitionedTable(schema, "signal", `date`sym)
```

---


## 53. 端到端流式流水线模板（示意）

```text
// 1) 共享流表
share streamTable(1:0, `ts`sym`price`size, [TIMESTAMP, SYMBOL, DOUBLE, INT]) as tick_stream
bar_out = streamTable(1:0, `ts`sym`avg_px, [TIMESTAMP, SYMBOL, DOUBLE])

// 2) 创建流引擎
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

// 3) 订阅输入流 -> 引擎
// subscribeTable(tableName=`tick_stream, actionName="bar_1m_sub", handler=engine, msgAsTable=true)

// 4) 输出落库
def persist_bar(t){
  loadTable("dfs://md_bar", "bar").append!(t)
}
// subscribeTable(tableName=`bar_out, actionName="bar_persist", handler=persist_bar, msgAsTable=true)
```

---


## 54. 查询模板（高频场景）

```text
// 1) asof join: 成交对齐报价
select * from aj(trade, quote, `ts)

// 2) 滚动窗口聚合
select sym, moving(avg, price, 60) as mavg_60 from tick

// 3) 分区裁剪查询
select * from bar where date>=2025.01.01 and date<=2025.01.31 and sym in `A`B`C
```

---


## 55. 参数化压测模板（示意）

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

// 参数
n = 1000000
syms = `A`B`C`D`E`F`G`H`I`J
batch = 200000

pt = loadTable("dfs://md_tick", "tick")

for(i in 0..(n/batch-1)){
  pt.append!(genTick(batch, syms))
}
```

---
