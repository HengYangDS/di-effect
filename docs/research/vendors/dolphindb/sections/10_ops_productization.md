# 10 Ops Productization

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
