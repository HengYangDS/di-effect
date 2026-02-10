# 03 Metadata And Runbooks

## 127. data map 健康评分计算模板（示意）

L1 核心指标权重:

| 指标 | 权重 | 计算 |
| --- | --- | --- |
| e2e_latency_p99 | 0.35 | 超阈值按比例扣分 |
| freshness_s | 0.25 | 超阈值按比例扣分 |
| patch_backlog_rows | 0.15 | 超阈值按比例扣分 |
| quality_pass | 0.15 | 失败直接扣 30 |
| pit_gap_count | 0.10 | >0 直接扣 20 |

示例公式:

- `score = 100 - sum(weight_i * penalty_i)`
- `status`: `green >= 90`, `yellow >= 75`, `red < 75`

Notes:

- 分数仅用于可视化与分层路由，不替代运行门禁。
- L2/L3 可降低延迟权重，提高质量与成本权重。

---


## 128. L1/L2/L3 运维手册模板（简版）

| Tier | 触发条件 | 处理动作 | 回滚/降级 | 责任 |
| --- | --- | --- | --- | --- |
| L1 | e2e P99 > 5s | 资源隔离 + 水位调整 | 降级到分钟级 | 平台/数据 |
| L1 | patch backlog > 阈值 | 暂停发布 + 回补 | 回滚到上版 | 数据 |
| L2 | 延迟 > 15m | 队列扩容 + 并发限制 | 降级为 T+1 | 平台 |
| L3 | 延迟 > 24h | 失败重跑 | 降级为历史快照 | 数据 |

Notes:

- L1 处理需在 5 分钟内完成初步止血。
- L2/L3 允许人工介入，但必须记录审计。

---


## 129. 回放/降级/回滚演练清单（建议）

| 演练项 | 频率 | 核心目标 | 验收 |
| --- | --- | --- | --- |
| L1 热路径回放 | 月度 | patch 机制稳定 | PIT 缺口为 0 |
| schema 回滚 | 季度 | 回滚窗口可执行 | 10 分钟内恢复 |
| 权限失误回收 | 月度 | 审计与撤销 | 5 分钟内撤销 |
| 冷热分层迁移 | 半年 | 成本可控 | 查询不降级 |

Notes:

- 演练产出必须进入 runbook 记录。
- 回放演练需覆盖交易高峰与低峰。

---


## 130. 订单簿与微观结构数据处理策略（建议）

目标: 在保留 L2/L3 细粒度数据的同时，确保 L1 热路径稳定。

核心策略:

- 原始更新流 `book_update` 追加写入 (append-only)，保证可回放。
- 维护 `book_state` (PKEY/内存表) 保存当前盘口状态，支撑查询与风控。
- 定期快照 `book_snapshot` (每 N 秒/每 M 条更新)，用于快速重建。
- `seq`/`exchange_ts` 保序与乱序校验，晚到进入 patch 通路。
- L1 服务只发布 top-of-book 或 top-N，完整深度只在研究侧开放。

示例字段 (建议):

- `date`, `ts`, `sym`, `side`, `price`, `size`, `level`, `action`, `seq`, `src`

Notes:

- 高频盘口建议分流计算资源，避免影响 minute/factor 热路径。
- `action` 统一定义 (`add`/`update`/`delete`) 以便重放一致。

---


## 131. 多源行情融合与一致性机制（建议）

融合目标: 提升数据可用性与可追溯性，避免单源失真。

关键做法:

- 每条记录保留 `src`, `ingest_time`, `latency_ms`, `quality_rank`。
- 形成 `primary` 与 `secondary` 策略: 交易时段优先主源，非交易时段降级。
- 通过 `best_quote`/`best_trade` 流聚合生成 “黄金源”。
- 若多源分歧超过阈值，触发 `quality.pass=false` 并写入异常报告。

一致性指标:

- 覆盖率 (coverage), 差异率 (divergence), 延迟偏差 (latency_delta)。
- 与 `data map health` 结合，用于路由与降级。

---


## 132. 交易日历与时区对齐策略（建议）

目标: 统一跨市场事件时间、交易日与会话切片。

建议表:

- `calendar`(trade_date, exch, tz, session_start, session_end, is_trading_day)
- `session`(trade_date, session_id, open_ts, close_ts, half_day_flag)

处理原则:

- 写入时统一落 `event_time` 与 `ingest_time`。
- `trade_date` 由 `calendar` 映射，不直接由 `date(event_time)` 推断。
- DST/半日市必须进入 `calendar`，避免 bar 错位。

企业行动:

- 复权因子与行动表独立管理，形成 `adj_factor` 视图。
- 复权处理在研究层/Serving 层显式区分，避免混口径。

---


## 133. 实时风险与限额监控流水线（建议）

目标: 利用流引擎完成实时风控与告警。

设计要点:

- `positions` 使用 PKEY/状态表保存当前持仓。
- 行情流与 `positions` 通过 `aj`/流 join 计算实时敞口。
- 关键指标 (VaR, Exposure, Limit) 写入 `risk_rt`。
- 超阈值触发告警并落入 `risk_alert` 表。

最低可用指标:

- `exposure_abs`, `exposure_net`, `var_1d`, `limit_breach_flag`

---


## 134. 特征服务化与在线/离线一致性（建议）

目标: 同一特征逻辑同时支撑研究与在线推理。

建议结构:

- `feature_registry`(feature_id, expr, window, version, owner, ttl)
- `feature_offline`(批处理结果, PIT 可回放)
- `feature_online`(流式实时结果, 低延迟)

一致性原则:

- 复用同一段 UDF/脚本逻辑，避免 “两套实现”。
- 使用 `as_of_time` + `valid_from/valid_to` 对齐历史与实时。
- `feature_version` 与 `schema.version` 绑定，回测可复现。

---
