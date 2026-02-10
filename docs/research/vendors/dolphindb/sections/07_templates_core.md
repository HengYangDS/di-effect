# 07 Templates Core

## 40. DolphinDB DDL 模板（量化数据平台）

- 说明: `date` 为分区列，写入前需设置 `date = date(ts)`
- 说明: 引擎参数请按场景指定（OLAP/TSDB/PKEY/IMOLTP/VectorDB/TextDB）

### 40.1 Tick 表（TSDB）

```text
// database: dfs://md_tick
// partition: VALUE(date) + HASH(sym)
db = database("dfs://md_tick", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`price`size`side`exch`seq,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, INT, SYMBOL, SYMBOL, LONG]
)

pt = db.createPartitionedTable(schema, "tick", `date`sym)
```

### 40.2 Bar 表（TSDB/OLAP）

```text
// database: dfs://md_bar
db = database("dfs://md_bar", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`open`high`low`close`volume`vwap,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, DOUBLE, DOUBLE, DOUBLE, LONG, DOUBLE]
)

pt = db.createPartitionedTable(schema, "bar", `date`sym)
```

### 40.3 订单簿快照（TSDB）

```text
// database: dfs://md_book
db = database("dfs://md_book", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`bid_px`bid_sz`ask_px`ask_sz,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE[], INT[], DOUBLE[], INT[]]
)

pt = db.createPartitionedTable(schema, "book", `date`sym)
```

### 40.4 维表（PKEY/OLAP）

```text
// database: dfs://ref
// engine: PKEY (if frequent updates)
db = database("dfs://ref", HASH, [100])

schema = table(
  1:0,
  `sym`exch`asset_class`tick_size`multiplier,
  [SYMBOL, SYMBOL, SYMBOL, DOUBLE, DOUBLE]
)

pt = db.createPartitionedTable(schema, "instrument", `sym)
```

### 40.5 因子表（OLAP）

```text
// database: dfs://factor
db = database("dfs://factor", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`factor_1`factor_2`meta,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, DOUBLE, STRING]
)

pt = db.createPartitionedTable(schema, "factor", `date`sym)
```

---


## 41. 批流一致脚本框架（示意）

```text
// 1) 定义因子函数
def factor_calc(t){
  select ts, sym, avg(price) as f1, std(price) as f2 from t group by sym, ts
}

// 2) 批处理回算
historical = loadTable("dfs://md_tick", "tick")
factor_hist = factor_calc(historical)

// 3) 流式处理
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

---


## 42. 压测脚本框架（示意）

```text
// 写入压测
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

// 查询压测
select avg(price) from pt where sym=`A and ts >= now()-60000
```

---


## 43. 5s SLA 落地清单（集中式非 colo）

### 43.1 数据路径与表策略

- tick/snapshot/minute 分离表，minute_base + minute_patch 追加写，读侧合并视图。
- 统一 event_time/ingest_time，严格窗口与 watermark 控制。
- 低延迟引擎用于 L1 热路径，批流统一用于 L2/L3 补齐。

### 43.2 资源与隔离

- 热路径专用计算与写入通道，避免研究/回算争抢。
- compute node 负责高并发分析，data node 保障写入与存储。
- 关键流表启用 HA，订阅链路容错与快速恢复。

### 43.3 监控与健康快照

- 监控指标: p99 端到端延迟、publish_delay、backlog、watermark lag。
- 数据地图展示最新健康分值与状态，历史时序留在监控系统。
- 质量与补丁回补状态必须可追踪与可审计。

### 43.4 POC 验收门槛

- L1: tick/snapshot/minute 端到端 P99 <= 5s。
- L2: 增量 enrich 5-15 min 内可用，延迟数据可 patch。
- L3: PIT 归档与回放一致性通过抽样对账。

---


## 44. POC 验收模板（可量化指标）

### 44.1 性能与延迟

| 指标 | 目标 | 备注 |
| --- | --- | --- |
| tick/snapshot/minute E2E P99 | <= 5s | event_time -> publish |
| tick/snapshot/minute E2E P95 | <= 2s | 关键交易时段 |
| minute publish_delay P99 | <= 5s | minute_end -> publish |
| patch backlog | <= 100k rows (gold) | 与 L1 阈值一致 |
| watermark lag P99 | <= 2s | 默认水位参考 |

### 44.2 吞吐与混合负载

| 指标 | 目标 | 备注 |
| --- | --- | --- |
| tick 写入吞吐 | 达到目标峰值 | 以业务峰值为基线 |
| snapshot 写入吞吐 | 达到目标峰值 | 同上 |
| 研究查询并发 | 不影响 L1 P99 | 隔离资源验证 |

### 44.3 正确性与治理

| 指标 | 目标 | 备注 |
| --- | --- | --- |
| PIT 对账差异 | <= 0.5% | 抽样窗口 |
| quality.pass | true | 关键质量检查 |
| lineage coverage | >= 0.95 | 金牌数据 |
| 审计事件 | 完整 | 覆盖运行/降级/回补 |

### 44.4 可用性与恢复

| 指标 | 目标 | 备注 |
| --- | --- | --- |
| 可用性 | >= 99.9% | 交易时段 |
| HA 切换 | <= 60s | controller + stream table |
| 回补耗时 | <= 30 min | 典型 1h 窗口 |

### 44.5 交付物清单

- SLA 仪表盘截图 + 原始监控导出。
- patch/backfill 记录与对账报告。
- 数据地图快照（含健康字段）。
- 资源隔离与并发测试报告。

---


## 45. POC 测试场景矩阵

### 45.1 场景覆盖

| 场景 | 数据集 | 负载 | 关键验证 |
| --- | --- | --- | --- |
| L1 热路径 | tick/snapshot/minute | 峰值写入 + 实时聚合 | P99 <= 5s, watermark lag |
| L2 增量补齐 | news/analyst | 1-5 min 频率 | patch 读侧一致性 |
| L3 PIT 归档 | fundamentals/daily | 夜间回算 | PIT 对账差异 |
| 混合负载 | L1 + research | 并发查询 | L1 延迟不抖动 |

### 45.2 故障与降级

- 断流/延迟: upstream 延迟 1-3 分钟，验证 patch 回补和降级策略。
- 节点重启: data node/compute node 重启，验证恢复时间与订阅连续性。
- 资源争用: 批量查询压测，验证 L1 SLA 保护与隔离策略。

---


## 46. 数据源接入映射（现有环境）

| 上游来源 | 推荐接入方式 | DolphinDB 能力 | 备注 |
| --- | --- | --- | --- |
| MySQL 同步 | CDC + 批量导入 | MySQL 插件 / ETL 入库 | 需验证 CDC 延迟与重复幂等 |
| FTP 文件 | 批量导入 | `loadTextEx` | 避免单文件超大；按分区切分 |
| 对象存储 | 批量导入 | S3/OSS 插件 + `loadTextEx` | 适合冷数据回放 |
| API 拉取 | 外部采集 -> 入库 | Python/Java API | 统一 event_time/ingest_time |
| MDL 日内传输 | 流式入库 | stream table + 引擎 | 关注 P99 延迟与回压 |
| colo 回传行情 | 流式入库 | stream table + 订阅 | 需要稳定 backhaul 链路 |
| 本地文件 | 批量导入 | `loadText`/`ploadText` | PoC 阶段快速验证 |

---


## 47. POC 实施节奏（参考）

### 47.1 2-4 周节奏

- 周 1: 集群部署与基线表结构、样本数据导入。
- 周 2: L1 热路径 PoC（tick -> minute_base -> patch -> publish）。
- 周 3: L2/L3 补齐与 PIT 对账，完成回放验证。
- 周 4: 混合负载压测 + HA 演练 + 报告输出。

### 47.2 退出标准

- L1 P99 <= 5s、patch backlog 可控。
- PIT 对账差异满足阈值，回放可重复。
- 资源隔离与故障恢复符合目标。

---
