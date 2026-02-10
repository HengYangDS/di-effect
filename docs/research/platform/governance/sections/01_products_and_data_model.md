## 115. L1 热路径数据产品样例（tick/snapshot/minute）

| dataset_id | tier | freshness_sla_s | publish_sla_s | retention | partition | notes |
| --- | --- | --- | --- | --- | --- | --- |
| ds://market/tick_rt | Gold | 5 | 5 | hot 30d + archive | date+sym | e2e P99 <= 5s |
| ds://market/snapshot_rt | Gold | 5 | 5 | hot 30d + archive | date+sym | book depth 可裁剪 |
| ds://market/minute_rt | Gold | 5 | 5 | hot 180d + archive | date+sym | patch 窗口 10-30m |

Notes:

- `publish_sla_s` 以 `event_time` 到对外可用为准。
- 超出热存的历史数据进入对象存储，仅保 PIT 可追溯。

---

## 116. 端到端样例：tick -> minute -> factor -> memmap

- Ingest: MDL/回传行情进入 `st_tick_raw`，落 `event_time/ingest_time`，执行去重与水位控制。
- Normalize: 写入 `tick_norm`（时序存储），补齐统一标识与 `valid_from/valid_to`。
- Aggregate: 时序引擎生成 `minute_base`，记录 `watermark_lag_s`。
- Patch: `minute_patch` 回补延迟 tick，`patch_backlog_rows` 控制在阈值内。
- Quality: 行数/空值/唯一性校验，`quality.pass=false` 直接阻断发布。
- Publish: 订阅/API 推送，写入 data map 健康快照。
- Export: `minute_base` 定期导出 parquet/arrow 或 `numpy.memmap` 供研究引擎消费。

Notes:

- `memmap` 导出以 `schema.name/version` 为索引，避免研究侧字段漂移。
- 回补完成后必须触发 PIT 一致性校验。

---

## 117. 数据地图实体样例（简版 JSON）

```json
{
  "dataset_id": "ds://market/minute_rt",
  "name": "minute_rt",
  "tier": "gold",
  "owner": "data-platform",
  "source": ["mdl", "ftp"],
  "schema": {"name": "minute_rt_v1", "version": "1.0.0"},
  "partition": {"type": "date+sym"},
  "sla": {"freshness_s": 5, "publish_s": 5},
  "lifecycle": {"retention_days": 30, "archive_uri": "oss://cold/market/minute"},
  "lineage": {"inputs": ["ds://market/tick_rt"], "outputs": ["ds://factor/alpha_base"]},
  "health": {"score": 95, "status": "green", "e2e_latency_ms_p99": 3800}
}
```

Notes:

- `health` 为 data map 扩展字段，不写入策略元数据键。
- `lineage.inputs/outputs` 用于回放与审计追溯。

---

## 118. 消费侧场景映射（建议）

| 消费方 | Tier | 访问方式 | 时效要求 | 备注 |
| --- | --- | --- | --- | --- |
| 研究/分析 | Silver | 批量/API | T+1/T+0 | 支持 as-of 与历史回放 |
| 策略研究 | Gold/Silver | API/订阅 | <= 5s/15s | 分层供给 |
| 实盘交易 | Gold | 订阅/接口 | <= 5s | 只读视图 |
| 风控 | Gold | API | <= 5s | 与实盘共用视图 |
| 报表 | Silver | 批量 | T+1 | 统一口径 |
| 数据服务 | Gold/Silver | API | <= 5s/15s | SLA 受控 |

Notes:

- 同一数据集支持多消费层级时必须显式 tier 与 SLA。
- 报表侧默认走 T+1 口径，避免与 L1 热路径争抢资源。

---

## 119. 批量数据产品样例（基本面/新闻/供应链/研报）

| dataset_id | tier | update_cycle | freshness_sla_s | retention | partition | notes |
| --- | --- | --- | --- | --- | --- | --- |
| ds://fundamental/finance_quarterly | Silver | quarterly | 86400 | hot 5y + archive | report_date+sym | PIT 必须严格 |
| ds://fundamental/valuation_daily | Silver | daily | 43200 | hot 3y + archive | trade_date+sym | 估值口径统一 |
| ds://news/sentiment_daily | Silver | daily | 43200 | hot 2y + archive | trade_date+sym | NLP 版本需固化 |
| ds://supplychain/relationship | Bronze | monthly | 259200 | hot 5y + archive | snapshot_date | 图谱口径需标注 |
| ds://analyst/report_daily | Silver | daily | 43200 | hot 2y + archive | trade_date+sym | 去重与版权合规 |

Notes:

- `update_cycle` 为业务口径，不等价于数据到达频率。
- 批量数据需提供 `as_of_time` 与 `version_tag`，保证回测可复现。

---

## 120. PIT as-of 口径与对账示例（扩展）

原则:

- `event_time` 代表业务发生时刻，`ingest_time` 代表入库时刻。
- PIT 以 `as_of_time` 作为查询锚点，必须使用 `valid_from/valid_to`。

示例查询（伪 SQL）:

```sql
select *
from fundamental.finance_quarterly
where sym = "600000"
  and valid_from <= as_of_time
  and (valid_to > as_of_time or isNull(valid_to));
```

对账建议:

- 关键字段行数对齐 + checksum 对齐。
- `as_of_time` 取交易日收盘后固定时间窗（例如 20:00）。
- 变更回放后需对 PIT 缺口与 diff 分布做复核。

---

## 121. 字段级权限与脱敏策略模板（示意）

| role | allow_fields | mask_fields | notes |
| --- | --- | --- | --- |
| role:research | * | - | 内部研究全量 |
| role:trading | ts,sym,price,volume | - | 交易只读 |
| role:external | ts,sym,close | close:round_2 | 外部访问 |

示例策略（JSON）:

```json
{
  "dataset_id": "ds://market/minute_rt",
  "rules": [
    {"role": "role:research", "allow": ["*"], "mask": []},
    {"role": "role:external", "allow": ["ts", "sym", "close"], "mask": ["close:round_2"]}
  ]
}
```

Notes:

- 脱敏应在视图层或 API 层实现，避免污染原始表。
- 审计必须记录访问人、时间、字段与策略版本。

---

## 122. 数据接入与入库策略矩阵（扩展）

| 源类型 | 模式 | 目标层 | 幂等键 | 典型延迟 | 回补策略 |
| --- | --- | --- | --- | --- | --- |
| MySQL 同步 | CDC + 批量 | Raw -> ODS | pk + op_ts | 1-10s | 以 op_ts 回放 |
| FTP 文件 | 批量 | Raw -> ODS | file_hash | 5-60m | 重放 + 去重 |
| 对象存储 | 批量 | Raw -> ODS | file_hash | 5-60m | 重放 + 去重 |
| API 拉取 | 拉取/回补 | Raw -> ODS | source_id | 1-30m | 回补窗口 |
| MDL 日内 | 流式 | Raw -> L1 | tick_id | 50ms-2s | patch 机制 |

Notes:

- Raw 层必须保存原始字段与来源标识。
- ODS 仅做规范化与去重，不做复杂计算。

---

## 123. 质量门禁阈值建议（按数据类型）

| 类型 | 关键检查 | 建议阈值 | 失败动作 |
| --- | --- | --- | --- |
| tick/snapshot | 去重率 | <= 0.5% | 阻断发布 |
| tick/snapshot | 时间乱序 | <= 0.1% | 触发回放 |
| minute | 缺口率 | <= 0.2% | patch 回补 |
| 日频 | 行数波动 | <= 2% | 进入隔离区 |
| 基本面 | 关键字段空值 | <= 0.5% | 阻断发布 |
| 新闻 | 去重率 | <= 2% | 降级告警 |

Notes:

- 阈值需按资产类别与交易所特性细分。
- Gold 数据集违反阈值直接阻断，Silver/Bronze 可降级。

---

## 124. 研究与生产一致性校验模板（建议）

步骤:

1. 固定 `schema.name/version` 与 `as_of_time`。
2. 研究环境与生产环境同时跑关键 DAG。
3. 对比 `row_count`、`checksum`、分位数统计。
4. 对 diff 明细做采样复核，记录偏差原因。

建议门槛:

- 行数偏差 <= 0.1%
- checksum 偏差必须为 0
- 关键统计分位偏差 <= 0.5%

---

## 125. 数据资产命名与版本规范（简版）

- `dataset_id`: `ds://{domain}/{name}`，避免环境前缀。
- `schema.name`: `{name}_v{major}`，例如 `minute_rt_v1`。
- `schema.version`: `major.minor.patch`，仅重大变更升 `major`。
- `partition`: 统一 `date+sym` 或 `trade_date+sym`，避免多样化。
- `tier`: 只允许 `gold/silver/bronze` 三类。

Notes:

- 命名与版本是多租户治理的第一道门禁。
- 生产禁止使用 `tmp`、`test`、`dev` 等非规范命名。

---

## 126. Lineage 与治理事件统一格式（简版）

事件类型建议:

- `ingest`, `transform`, `publish`, `backfill`, `schema_change`
- `quality_gate`, `access_grant`, `access_revoke`

事件模板（JSON）:

```json
{
  "event_id": "evt_20260210_001",
  "event_type": "transform",
  "ts": "2026-02-10T12:00:00Z",
  "dataset_id": "ds://market/minute_rt",
  "schema": {"name": "minute_rt_v1", "version": "1.0.0"},
  "producer": "dagster:minute_pipeline",
  "inputs": ["ds://market/tick_rt"],
  "outputs": ["ds://market/minute_rt"],
  "metrics": {"row_count": 1200000, "checksum": "md5:xxxx"},
  "result": "success"
}
```

Notes:

- 事件落地后同步到 data map lineage 与审计日志。
- `schema_change` 必须包含变更原因与回滚窗口。

---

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
