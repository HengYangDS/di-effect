## 56. POC 证据包模板（建议）

### 56.1 证据清单

- `sla_metrics.csv`: L1/L2/L3 延迟与吞吐指标。
- `health_snapshot.json`: 数据地图健康快照（含健康字段）。
- `backfill_report.json`: 回补窗口与对账结果。
- `lineage_snapshot.json`: lineage 输出快照。
- `ops_drill.md`: HA 切换与故障演练记录。

### 56.2 证据包摘要模板（JSON）

```json
{
  "run_id": "poc_2026_02_10",
  "window": "2026-02-01/2026-02-10",
  "datasets": ["ds://market/minute_rt", "ds://market/minute_pit"],
  "sla": {
    "p99_e2e_s": 4.8,
    "p99_publish_delay_s": 4.6,
    "patch_backlog_rows": 80000
  },
  "consistency": {
    "pit_diff_pct": 0.3,
    "replay_idempotent": true
  },
  "reliability": {
    "availability_pct": 99.92,
    "rto_s": 45
  },
  "notes": ["pass", "ready for pilot"]
}
```

---

## 57. 订阅与容错模板（流式运营）

### 57.1 订阅策略

- 为每个订阅设置明确的 `actionName`，用于重复订阅与恢复识别。
- 批量模式优先 (`msgAsTable=true`)，降低回调开销。
- 订阅逻辑与落库逻辑解耦，避免阻塞订阅线程。

### 57.2 幂等与去重

- 以 `seq`/`trade_id`/`order_id` 作为幂等键。
- 关键链路写入前先执行去重检查或幂等更新。

### 57.3 恢复策略

- 记录最后处理的 `ts/seq`，重启时从该位置回放。
- 对于延迟或乱序数据，进入 patch 通路统一回补。

### 57.4 运行监控

- 使用 `getStreamingStat` 监控 backlog 与订阅吞吐。
- 设置延迟阈值告警，避免积压失控。

---

## 58. 回补与修复（Patch/Backfill）

### 58.1 核心原则

- 实时链路输出 L1，延迟/乱序进入 patch 表。
- patch 表与 base 表合并视图用于下游消费。

### 58.2 回补模式

- 按时间窗口回放历史数据，重新计算指标或因子。
- 使用历史回放能力对齐实时逻辑，确保一致性。

---

## 59. PIT/CDC 方案模板（设计要点）

### 59.1 PIT 表设计

- 明确 `as_of_date`/`snapshot_date` 分区列。
- 记录变更版本、变更时间与来源系统。

### 59.2 CDC 与状态表

- 使用 PKEY 表保存当前态。
- 定期快照至 OLAP 形成历史视图。

### 59.3 PIT as-of 查询模板（示意）

```sql
asof_ts = timestamp("2026.02.10 09:35:00")
select * from minute_pit
where asof_ts >= valid_from and asof_ts < valid_to
```

Notes:

- `valid_from/valid_to` 由 PIT/CDC 产出。
- 若存在 patch 回补，优先读取 PIT 视图而非 base 表。

---

## 60. 关键查询优化模板

### 60.1 分区裁剪优先

- 查询必须包含 `date` 与 `sym` 等分区列。
- 避免跨分区全量扫描。

### 60.2 典型优化路径

- 成交/报价对齐使用 `aj`。
- 滚动窗口计算使用 `moving` 类函数。

---

## 61. 性能与可靠性调优清单（简版）

- 分区设计以访问模式优先，避免过细分区。
- 关键实时链路与批处理任务隔离。
- compute node 承担高并发查询与流计算。
- 监控流延迟、backlog 与资源水位。

---

## 62. 命名规范与元数据标准（建议）

### 62.1 数据集命名

- `{domain}_{zone}_{granularity}`: `md_raw_tick`, `md_clean_bar`, `factor_feature_daily`
- 统一数据域前缀: `md`/`trade`/`risk`/`nav`

### 62.2 字段命名

- 时间字段: `ts`（事件时间）+ `date`（分区列）
- 标的字段: `sym`
- 账户字段: `account`

### 62.3 元数据登记

- owner, schema_version, refresh_sla, quality_level
- 变更必须记录在元数据与审计中

### 62.4 数据集接入最小元数据清单

- `dataset.id`, `catalog.owner`, `catalog.tier`
- `schema.name`, `schema.version`
- `governance.classification`, `ownership.team`
- `obs.freshness_sla_s` (L1/L2)
- `lifecycle.retention_days`, `lifecycle.archive_uri`
- `lineage.emit` 与 `inputs/outputs` (可追溯)

---

## 63. 多租户与资源隔离（建议）

- 研究与生产分离：独立 compute 资源池
- 批作业与实时流隔离：避免 P99 被批量作业拖垮
- 高风险查询需受控：排队或限流
- 逻辑隔离：`tenant_id` + 行级过滤 + 视图层脱敏
- 物理隔离：关键租户单库/单表，避免争抢
- 混合策略：Gold 数据物理隔离，Silver/Bronze 逻辑隔离

Notes:

- 权限与脱敏由 `governance.classification` 触发。
- `ownership.team` 绑定运行责任与审计归属。

---

## 64. 发布与变更管理

- 升级前核对兼容级别与变更列表
- 关键脚本变更必须回归验证
- 版本发布使用灰度流程

### 64.1 生产变更门禁模板

| 关口 | 最小要求 | 审计字段 |
| --- | --- | --- |
| 变更申请 | 影响评估、回放窗口 | `release.version`, `ownership.team` |
| 灰度 | 10% 流量或 1-2 交易日 | `canary.percent`, `canary.window` |
| 门禁 | `quality.pass` 与 SLA 达标 | `obs.freshness_sla_s`, `quality.profile` |
| 回滚 | 触发条件与目标版本 | `rollback.trigger`, `rollback.target` |

Notes:

- 高影响变更需附带 lineage diff 与影响范围。
- 门禁策略与 runbook 保持一致，避免双标。

---

## 65. 数据产品化与服务层

- Feature 表与 Serving 表区分
- 下游访问优先读取 Serving 视图或物化表
- 数据产品需配套质量与 SLA 指标

### 65.1 数据产品发布流程（L1/L2/L3）

- L1 (Hot): 发布 v0 minute_base 与 patch，先保低延迟，健康分值与 SLA 快照必须可见。
- L2 (Warm): 1-5 min 内 enrich 补齐，标记 patch 版本，质量与血缘必须齐备。
- L3 (Cold/PIT): T+0/T+1 归档，确保 PIT 一致性，提供回放窗口与一致性报告。

---

## 66. 研究到生产交付流程（模板）

1. 因子研发: 批处理验证正确性
2. 回放验证: 历史回放与实时一致性对齐
3. 流计算上线: Reactive State Engine
4. 生产监控: SLA + 质量监控

---

## 67. SLI/SLO 模板（量化平台）

- SLI: P99 流延迟、P95 查询延迟、写入吞吐
- SLO: L1 P99 <= 5s, L2 <= 15m, L3 <= 24h
- SLA: 99.9% 可用性与可追溯性

### 67.1 数据集分级与 SLA 矩阵（对齐）

| Tier | 适用场景 | L1 E2E P99 | L2 可用性 | L3 归档 | 备注 |
| --- | --- | --- | --- | --- | --- |
| Gold | 实盘/风控 | <= 5s | <= 5 min | T+0/T+1 | 关键业务 |
| Silver | 研究/挖掘 | <= 15s | <= 30 min | T+1 | 可接受延迟 |
| Bronze | 实验/临时 | <= 60s | <= 2h | T+2 | 低优先级 |

Notes:

- SLA 默认由 `catalog.tier` 驱动，可按数据集单独覆盖。
- 覆盖需记录审计与回滚计划。

---

## 68. 运营 Runbook（高频操作）

### 68.1 日常健康检查

- 订阅延迟是否越界（backlog 是否持续增长）
- 关键表写入是否稳定（吞吐与错误率）
- 关键视图是否可读（延迟与一致性）

### 68.2 订阅异常处理

- 判断是否为上游断流或网络抖动
- 重新建立订阅并从最后 offset 继续
- 对延迟数据统一进入 patch 通路

### 68.3 回补流程

- 回补窗口与数据域确认
- 回放历史数据并重新计算
- 对账验证后发布修复结果

### 68.4 L1 热路径异常与降级清单（简版）

| 触发 | 判断信号 | 降级动作 | 恢复条件 |
| --- | --- | --- | --- |
| E2E P99 > 5s | `e2e_latency_ms` | 丢弃重计算指标，仅保 OHLCV | 3 个窗口恢复 |
| publish_delay > 5s | `publish_delay_ms` | 提高 watermark 或缩短聚合 | backlog 清零 |
| patch backlog 激增 | `patch_backlog_rows` | 批量 patch 回补 | patch 低位 |
| 订阅异常 | `sub_error_rate` | 重启订阅或切换备用 | 订阅恢复 |
| 写入失败 | `write_error_rate` | 切换热备表/节点 | 写入稳定 |

Notes:

- 降级动作需记录审计，明确开始与结束时间。
- 恢复后触发回补与一致性验证。

---

## 69. 数据接入与标准化（模板）

### 69.1 统一事件字段

- `event_time`: 原始事件发生时间
- `ingest_time`: 系统入库时间
- `source_id`: 数据来源标识
- `seq`: 幂等序列

### 69.2 接入模式

- 批量: 文件/对象存储 -> `loadTextEx` -> Raw
- 流式: stream table -> 引擎 -> Clean/Feature
- CDC: 变更流 -> PKEY 当前态 -> OLAP 历史快照

---

## 70. Schema 演进与回归策略

- 增加字段优先，避免破坏兼容
- 重要字段变更需双写与比对
- 变更前后保持同口径视图，平滑迁移
- 版本化 `schema.name`/`schema.version`，默认 backward 兼容
- 非兼容变更必须配套回放窗口与回滚路径
- 回放应使用 PIT/patch 机制，避免重写热表

---

## 71. Serving 与物化视图（建议）

- 高频查询优先走 Serving 表或物化视图
- Serving 表按 query pattern 设计字段与分区
- 定期刷新或增量更新，保证稳定 SLA

---

## 72. 自动化测试与门禁

- POC 进入生产前必须完成 L1/L2/L3 三层验证
- 自动化压测脚本与 SLA 报告必须存档
- 引入质量门禁（不达标不可发布）

### 72.1 发布回归与指标对比

- 发布前对关键查询与流延迟做基线对比
- 发布后 24h 内执行回归并对比指标
- 关键差异必须记录在变更日志中

---

## 73. 人员与能力建设

- 平台团队: 集群运维与性能优化
- 数据团队: 建模与质量治理
- 量化团队: 因子逻辑与策略消费
- 安全团队: 权限与审计

---

## 74. 持续改进闭环

- 每月复盘: SLA/成本/质量
- 分区与索引优化计划
- 新功能评估（CEP、VectorDB、TextDB）

---

## 75. 数据产品契约模板（API/服务层）

### 75.1 数据集契约字段

- `name`: 数据集名称
- `owner`: 负责人
- `schema_version`: 版本
- `refresh_sla`: 刷新频率
- `quality_level`: 质量等级

### 75.2 服务契约模板（示意）

```json
{
  "dataset": "md_clean_tick",
  "owner": "data-platform",
  "schema_version": "v1",
  "refresh_sla": "5s",
  "quality_level": "gold",
  "access": {
    "protocols": ["jdbc", "rest", "stream_sub"],
    "default_view": "md_clean_tick_v"
  }
}
```

### 75.3 数据服务/API 合同模板（简版）

```json
{
  "name": "market_minute_rt",
  "dataset_id": "ds://market/minute_rt",
  "schema_name": "minute_rt_v1",
  "owner": "data-platform",
  "tier": "gold",
  "sla_max_duration_s": 2,
  "freshness_sla_s": 5,
  "rate_limit_qps": 200,
  "fields": ["ts", "sym", "open", "high", "low", "close", "vwap", "volume"],
  "access": {
    "roles": ["role:trading", "role:risk"],
    "mask": []
  }
}
```

Notes:

- API 合同需与 `catalog.*` 与 `schema.*` 对齐。
- 变更必须走门禁与回滚流程（见第 64 节）。

### 75.4 版本化与弃用策略（建议）

- API 与数据集同时版本化，旧版本保留过渡期。
- 重大变更必须提供回滚窗口与替代字段说明。
- 版本变更需同步到 data map 与审计日志。

---

## 76. 数据字典与质量规则（模板）

### 76.1 字段字典模板

| 字段 | 类型 | 说明 | 质量规则 |
| --- | --- | --- | --- |
| ts | TIMESTAMP | 事件时间 | 非空 |
| sym | SYMBOL | 标的代码 | 维表可查 |
| price | DOUBLE | 价格 | >= 0 |
| size | INT | 数量 | > 0 |

### 76.2 质量规则清单（示意）

- ts 非空且递增
- sym 必须存在于 instrument
- price >= 0
- size > 0

---

## 77. 数据视图与物化策略

- 统一 view 作为对外接口
- 高并发查询预先物化
- 物化表按 SLA 刷新或增量更新

---

## 78. 事件溯源与审计

- 记录数据写入事件与变更日志
- 对关键视图变更建立审计流程
- 保留关键算子版本与脚本版本

---

## 79. 研发与生产隔离

- 研究环境独立 compute pool
- 生产环境资源隔离与限流
- 测试/开发数据与生产数据隔离

---

## 80. 服务化接口设计（模板）

### 80.1 JDBC 查询服务

- 只读账号 + 只读视图
- 强制查询超时与并发限制

### 80.2 REST/HTTP 查询服务

- 提供标准查询接口与版本化路径
- 返回标准化 JSON/CSV

### 80.3 流订阅服务

- 订阅按主题区分（tick/bar/factor）
- 推送为增量数据，避免全量重算

---

## 81. 运维脚本模板（示意）

### 81.1 订阅重建

- 停止旧订阅
- 重建订阅并恢复 offset
- 确认 backlog 是否下降

### 81.2 回补演练

- 执行历史回放
- 生成 patch 表
- 对账并发布修复

---

## 82. 数据域字典（示意）

| 数据域 | 表 | 关键字段 | 质量规则 |
| --- | --- | --- | --- |
| md | tick | ts, sym, price | ts 非空, price >=0 |
| trade | trade | ts, sym, qty | qty >0 |
| risk | risk_metrics | date, var | var 非空 |

---

## 83. 自动化回归场景（模板）

- 兼容性升级后执行全量查询对比
- 批流一致性验证
- SLA 回归测试

---

## 84. 接口契约示例（REST/JDBC/Stream）

### 84.1 REST 查询（示意）

```json
{
  "query": "select * from md_clean_tick_v where sym in ['A','B'] and date>=2025.01.01",
  "timeout_ms": 3000,
  "limit": 100000
}
```

### 84.2 JDBC 查询约束

- 只读账号访问只读视图
- 强制超时与最大结果行数

### 84.3 流订阅契约

- topic: `tick`, `bar`, `factor`
- schema: `ts`, `sym`, `payload`
- 增量推送，禁止全量扫描

---

## 85. 监控看板布局（建议）

- Ingest: 写入吞吐、错误率、延迟
- Stream: end-to-end lag、backlog、订阅成功率
- Query: P50/P95/P99、慢查询比例
- Storage: 分区大小、DFS 副本状态
- System: CPU/RAM/disk IO/network

---

## 86. 容量估算公式（简版）

- 存储容量 = 日增量行数 * 行大小 * 保留天数 * 副本数
- 热数据内存 = 热分区数据量 * 访问比例
- 计算资源 = 峰值 QPS * 平均耗时 / 并发目标

---

## 87. 分区与索引调优（经验模板）

- 核心表必须包含 `date` 与 `sym` 分区列
- 哈希桶数与数据节点数成比例
- 若使用 TSDB，可考虑设置合理 `sortKey` 优化查询

---

## 88. 资源治理策略（执行要点）

- L1 热路径固定资源池，实时流与批作业分离
- 研究查询配额与限流，避免挤压热路径
- 存储成本以 dataset tier + retention 驱动，超限必须审批
- 关键回放与补齐保留 10-15% 资源冗余
- 预算控制绑定 `ownership.team` 以便追责

---

## 89. 研发发布机制（模板）

- 研发代码入库并版本化
- 回放验证通过后进入灰度
- 生产切换后保留回滚窗口

---

## 90. 多集群协同（可选）

- 跨集群订阅用于容灾与多地域分发
- 关键数据只保留单一写入源，避免双写冲突

---
