# 14 Scale And SLA

## 99. 5s SLA 预算拆解（模板）

| 阶段 | 预算 (P99) | 主要信号 | 备注 |
| --- | --- | --- | --- |
| Ingest/Backhaul | <= 1.5s | `ingest_lag_ms` | 含中心化回传与协议解码 |
| Normalize/Dedupe | <= 0.7s | `normalize_ms` | 仅字段映射与去重 |
| Aggregate/Write | <= 2.0s | `write_ms` | minute_base 写入 |
| Publish | <= 0.8s | `publish_ms` | 发布到订阅端 |
| Total | <= 5.0s | `e2e_latency_ms` | L1 端到端目标 |

Notes:

- 预算需在交易高峰与波动期同时满足。
- `watermark` 调整仅用于缓解短期回压，不应成为常态。

---


## 100. 规模扩展假设（200 -> 1000 数据集）

| 维度 | 200 集 | 1000 集 | 关键动作 |
| --- | --- | --- | --- |
| 元数据管理 | 半自动登记 | 自动化同步 | data map 自动生成 |
| 分区策略 | 按日期+标的 | 统一模板 | 强制模板化 |
| 计算并发 | 单池混跑 | 多池隔离 | L1/L2/L3 独立池 |
| 成本控制 | 人工评估 | 自动阈值 | 预算阈值报警 |

Notes:

- 扩展前需完成数据集分级与 owner 绑定。
- 元数据与血缘必须同步扩展，否则平台可维护性下降。

---


## 101. Go/No-Go 决策门槛（建议）

- L1 P99 <= 5s 且稳定覆盖 95% 交易时段。
- patch backlog 长期低于 gold 阈值（<= 100k rows）。
- PIT 对账差异 <= 0.5%，且回放可重复。
- HA 演练满足 RTO <= 60s，恢复后无数据缺口。
- 运维与安全审计通过，运行手册已固化。

---


## 102. 数据成本优化与冷热分层（扩展）

- 冷热分层按访问频率与 SLA 划分
- 高价值特征留在热层，历史原始数据转冷层
- 定期聚合与降采样降低存储成本

---


## 103. 多市场/多时区处理规范

- 统一事件时间与入库时间
- 存储时保留原时区标识
- 对外服务统一输出标准时区

---


## 104. 灾备与多活策略（概念）

- 单写多读，避免双写冲突
- 关键表在主从或多集群备份
- 演练脚本纳入常规运维

---


## 105. 错误预算与 SLA 治理

- 每月 SLA 达标率与错误预算
- 超预算触发降级或限流
- 用预算驱动性能优化优先级

---


## 106. 自动化运营与平台治理

- 关键任务自动巡检与告警
- 异常回补流程标准化
- 指标与成本统一纳入治理面板

---


## 107. 多资产类别数据模型扩展（建议）

### 107.1 股票与 ETF

- `sym`, `exch`, `lot_size`, `sector`, `board`
- 公司行动表与除复权字段单独管理

### 107.2 期货

- `contract`, `expiry`, `multiplier`, `margin_rate`
- 主力/次主力滚动规则单独维护

### 107.3 期权

- `underlying`, `strike`, `expiry`, `option_type`, `multiplier`
- 波动率面与 Greeks 作为独立风险表

### 107.4 外汇与利率

- `ccy_pair`, `tenor`, `curve_id`
- 曲线与贴现因子表统一管理

### 107.5 债券

- `issuer`, `coupon`, `maturity`, `day_count`
- 估值曲线与现金流表分离

### 107.6 资产类别表结构示例（DDL）

#### 107.6.1 股票（Equity）

```sql
// database: dfs://equity_ref
db = database("dfs://equity_ref", HASH, [100])
schema = table(1:0, `sym`exch`lot_size`sector`board, [SYMBOL, SYMBOL, INT, SYMBOL, SYMBOL])
pt = db.createPartitionedTable(schema, "equity_ref", `sym)
```

#### 107.6.2 期货（Futures）

```sql
// database: dfs://futures_ref
db = database("dfs://futures_ref", HASH, [100])
schema = table(1:0, `contract`underlying`expiry`multiplier`margin_rate, [SYMBOL, SYMBOL, DATE, DOUBLE, DOUBLE])
pt = db.createPartitionedTable(schema, "futures_ref", `contract)
```

#### 107.6.3 期权（Options）

```sql
// database: dfs://options_ref
db = database("dfs://options_ref", HASH, [100])
schema = table(1:0, `option_id`underlying`strike`expiry`option_type`multiplier, [SYMBOL, SYMBOL, DOUBLE, DATE, SYMBOL, DOUBLE])
pt = db.createPartitionedTable(schema, "options_ref", `option_id)
```

#### 107.6.4 外汇（FX）

```sql
// database: dfs://fx_ref
db = database("dfs://fx_ref", HASH, [50])
schema = table(1:0, `ccy_pair`tenor`curve_id, [SYMBOL, SYMBOL, SYMBOL])
pt = db.createPartitionedTable(schema, "fx_ref", `ccy_pair)
```

#### 107.6.5 债券（Bond）

```sql
// database: dfs://bond_ref
db = database("dfs://bond_ref", HASH, [100])
schema = table(1:0, `bond_id`issuer`coupon`maturity`day_count, [SYMBOL, SYMBOL, DOUBLE, DATE, SYMBOL])
pt = db.createPartitionedTable(schema, "bond_ref", `bond_id)
```

---


## 108. TSDB/OLAP 索引与排序策略（建议）

- TSDB: 高频写入 + 时序查询，优先 `sym+ts` 排序（`sortKey`）
- OLAP: 宽表分析 + 批量聚合，避免过度频繁的小写入
- 查询必须包含分区列，确保裁剪
- 避免在高基数字段上做错误排序导致写入退化

---


## 109. 延迟/乱序数据处理（建议）

- 使用 `acceptedDelay` 等窗口参数吸收短期乱序
- 超出窗口的数据进入 patch 通路
- watermark 仅用于短期缓冲，不作为常态策略

---


## 110. 多环境配置与发布策略

- Dev/Staging/Prod 分离
- 配置变更必须回归验证
- 发布前后对关键查询与流延迟做对比

---
