# 平台治理与运行模板（独立研究文档）

- 状态: Draft
- 更新日期: 2026-02-10
- 范围: 平台通用治理模板、运行手册与指标体系
- 说明: 从厂商评估文档迁移的通用部分，编号保留用于追溯
- 规范性措辞: 仅用于研究建议，落地以 SSOT 为准
- SSOT 参考:
  - docs/ssot/guides/data-platform/06_GOVERNANCE_OBSERVABILITY.md
  - docs/ssot/guides/data-platform/07_OPERATIONS/03_GOVERNANCE_COMPLIANCE.md
  - docs/ssot/guides/data-platform/07_OPERATIONS/04_RELIABILITY_INTEGRATION.md
  - docs/ssot/guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md
  - docs/ssot/guides/data-platform/14_DOMAIN_MODELING.md

---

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

## 135. 服务层性能优化与查询加速（建议）

目标: 把热点查询从分析路径剥离，稳定 P95/P99。

手段组合:

- 预聚合: minute/daily 表作为 Serving 基础。
- 热点缓存: 热数据落内存表/本地 compute 节点。
- 查询模板化: 固定 `date+sym` 筛选与字段裁剪。
- 宽表与窄表分离: 宽表用于离线分析，窄表用于实时。

验证指标:

- P95 查询延迟、缓存命中率、热点分区访问比例。

---

## 136. 大规模回放与回测加速策略（建议）

目标: 在不影响热路径的情况下进行批量回测与重算。

策略要点:

- 按 `date`/`sym` 分片并行回放，绑定 batch pool。
- 通过 `replay` 驱动流引擎，确保批流一致。
- 为每次回放生成 `run_id` 与 `checkpoint`，支持中断续跑。
- 回放结果必须进入 `quality` 与 `pit` 对账流程。

---

## 137. 成本归因与使用度量（建议）

目标: 让平台具备可解释的成本与价值回收机制。

关键字段:

- `ownership.team`, `cost.center`, `dataset.tier`
- 使用指标: `query_count`, `bytes_read`, `cpu_seconds`

简化计费公式 (示意):

- `cost = storage_gb * unit_price + cpu_seconds * unit_price + bytes_read * unit_price`

用途:

- 识别 “高成本低价值” 数据集，触发降级或归档。
- 为资源扩容与预算提供量化依据。

---

## 138. 能力成熟度模型（建议）

阶段划分:

- L0: 数据可用 (有导入、无标准)
- L1: 结构标准化 (schema/partition 统一)
- L2: SLA 可控 (延迟/质量可观测)
- L3: 数据产品化 (契约/版本/服务)
- L4: 自动化治理 (健康评分 + 成本闭环)

演进触发:

- L1 -> L2: 热路径 SLA 达标且可回放
- L2 -> L3: 数据契约与门禁生效
- L3 -> L4: 质量/成本/血缘进入统一治理面板

---

## 139. 多资产类别分区与字段差异（扩展）

| 资产 | 关键字段扩展 | 分区建议 | PIT/口径要点 |
| --- | --- | --- | --- |
| 股票 | sym, adj_factor, suspend_flag | date+sym | 复权因子与停复牌必须可回放 |
| 期货 | inst_id, expiry, roll_tag | date+inst_id | 主力/连续口径需固化 |
| 期权 | opt_id, strike, call_put, expiry | date+opt_id | 行权价与到期日视图一致 |
| 外汇 | ccy_pair, venue, quote_type | date+ccy_pair | 24x5 会话以 calendar 控制 |
| 指数 | index_id, member_set, weight | date+index_id | 成分调整需可追溯 |

Notes:

- 交易日与时区由 `calendar` 统一映射，避免口径漂移。
- 同一资产类别必须统一合约/标的编码规范。

---

## 140. 多租户计费与容量预测模板（扩展）

计费字段建议:

- `tenant_id`, `cost_center`, `workload_type`, `dataset.tier`

分摊公式（示意）:

- `compute_cost = cpu_core_hours * price_cpu + mem_gb_hours * price_mem`
- `storage_cost = hot_gb_month * price_hot + cold_gb_month * price_cold`
- `network_cost = egress_gb * price_egress`

容量预测（示意）:

- `daily_ingest_gb = rows_per_day * avg_row_bytes / 1e9`
- `storage_gb = daily_ingest_gb * retention_days * replica_factor / compression_ratio`
- `peak_write_mb_s = peak_rows_s * avg_row_bytes / 1e6`

Notes:

- L1 热路径资源独立计费，避免研究任务挤占。
- 预测需包含 20-30% 峰值冗余，覆盖市场波动日。

---

## 141. 数据产品发布验收清单（扩展）

验收门槛:

- L1 tick/snapshot/minute P99 <= 5s，且覆盖 95% 交易时段。
- 质量门禁通过（见第 123 节），PIT 缺口为 0。
- data map/lineage/审计事件齐全，角色权限验证通过。
- 回滚与降级流程已演练并留档。

验收产出:

- `sla_metrics.csv`, `quality_report.json`, `lineage_snapshot.json`
- `release_notes.md`, `runbook.md`, `diff_report.md`

Notes:

- 验收未通过必须阻断发布并进入隔离区。
- 生产开放前需完成服务层限流与配额配置。

---

## 142. 数据地图健康评分与告警路由（模板）

健康状态路由:

| 状态 | 评分 | 触发条件示例 | 响应要求 |
| --- | --- | --- | --- |
| green | >= 90 | 全部 SLA 达标 | 例行巡检 |
| yellow | 75-89 | P99 接近阈值 | 30 分钟内确认 |
| red | < 75 | SLA 违约/质量失败 | 5 分钟内止血 |

告警事件（JSON）:

```json
{
  "event_type": "health_alert",
  "dataset_id": "ds://market/minute_rt",
  "score": 72,
  "status": "red",
  "signals": {"e2e_latency_ms_p99": 6200, "quality_pass": false},
  "runbook_id": "rbk_l1_hotpath_001",
  "owner": "data-platform",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- 告警规则必须与 runbook 阈值一致，避免双标。
- `status` 仅用于路由，最终行动以 runbook 为准。

---

## 143. 多租户隔离与字段级权限执行流程（建议）

执行流程:

1. 提交访问申请，绑定 `tenant_id`、`role`、`dataset_id`。
2. 审批通过后生成策略版本，落入权限仓库与审计日志。
3. 在视图层/API 层执行字段级过滤与脱敏。
4. 周期性复核与权限回收，形成合规报告。

隔离层级建议:

| 层级 | 手段 | 适用场景 |
| --- | --- | --- |
| 物理隔离 | 独立集群/库 | 高敏数据 |
| 逻辑隔离 | tenant_id + 视图 | 多租户共享 |
| 行级隔离 | 行过滤策略 | 多业务线 |
| 字段隔离 | mask/allow 列表 | 外部或低权限 |

审计事件（JSON）:

```json
{
  "event_type": "access_grant",
  "tenant_id": "tenant_alpha",
  "role": "role:research",
  "dataset_id": "ds://fundamental/finance_quarterly",
  "policy_version": "v3.2.1",
  "approved_by": "owner:governance",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- 权限变更必须触发 `access_grant/access_revoke` 事件。
- 字段级策略应避免写入原始表，统一在服务层执行。

---

## 144. 回放/补齐/修订作业编排与产出报表模板（建议）

作业类型:

| 类型 | 触发 | 目标 | 资源池 |
| --- | --- | --- | --- |
| replay | 历史重算 | 批量回放一致性 | batch |
| patch | 延迟修补 | L1/L2 数据补齐 | patch |
| revise | 口径修订 | 修订版本产出 | batch |

作业规范字段:

- `run_id`, `dataset_id`, `window_start`, `window_end`
- `job_type`, `priority`, `dry_run`, `approval_id`
- `target_schema`, `target_version`, `result_uri`

产出报表（JSON）:

```json
{
  "run_id": "replay_20260210_001",
  "dataset_id": "ds://market/minute_rt",
  "window": {"start": "2026-02-01", "end": "2026-02-07"},
  "rows_in": 120000000,
  "rows_out": 119998000,
  "pit_gap_count": 0,
  "quality_pass": true,
  "diff_count": 12,
  "checksum": "md5:xxxx",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- 回放作业不得占用 L1 热路径资源池。
- 修订任务需保留旧版本并提供可回滚窗口。

---

## 145. 作业编排与依赖治理（建议）

目标: 将批处理/回放/维护任务纳入统一编排与 SLA 管控。

作业类型:

- ingest: 数据接入与规范化
- transform: 清洗/聚合/特征计算
- replay/patch: 回放与补齐
- maintenance: 压缩/归档/重平衡

作业元数据字段（建议）:

| 字段 | 说明 | 示例 |
| --- | --- | --- |
| job_id | 作业唯一标识 | `job_minute_aggregate` |
| job_type | 类型 | `transform` |
| schedule | 调度 | `0 */1 * * *` |
| window | 处理窗口 | `trade_date=today-1` |
| pool | 资源池 | `batch` |
| deps | 依赖 | `ingest_tick_clean` |
| sla_s | SLA 秒 | 1800 |
| retries | 重试 | 2 |
| timeout_s | 超时 | 3600 |
| output | 产出表 | `ds://market/minute_rt` |

注册示例（JSON）:

```json
{
  "job_id": "job_minute_aggregate",
  "job_type": "transform",
  "schedule": "0 */1 * * *",
  "window": "trade_date=today-1",
  "pool": "batch",
  "deps": ["job_tick_clean"],
  "sla_s": 1800,
  "retries": 2,
  "timeout_s": 3600,
  "output": "ds://market/minute_rt"
}
```

Notes:

- `window` 必须基于 `calendar` 计算，避免跨市场错位。
- 关键作业必须落 `run_id` 与 `schema.version`，保证可追溯。

---

## 146. 流控与背压治理策略（建议）

目标: 在峰值行情下保护 L1 热路径并避免级联抖动。

关键监控:

- `backlog_rows`, `queue_len`, `watermark_lag_ms`
- `publish_delay_ms`, `sub_error_rate`

处置策略:

- 轻度: 调整允许迟到窗口/`watermark`，短期吸收乱序。
- 中度: 降级输出为 OHLCV 或 top-of-book，暂停重计算指标。
- 重度: 进入 patch 通路，冻结发布并触发回放。

状态机（建议）:

| 状态 | 触发 | 动作 | 退出条件 |
| --- | --- | --- | --- |
| normal | backlog < 阈值 | 正常发布 | - |
| warning | backlog 上升 | 水位调整 | 3 个窗口恢复 |
| degrade | 延迟超阈值 | 输出降级 | backlog 下降 |
| recover | 回补完成 | 恢复发布 | 质量门禁通过 |

Notes:

- 每次降级必须记录审计事件与开始/结束时间。
- 降级策略必须与第 68 节 runbook 一致。

---

## 147. 语义层指标口径与版本管理（建议）

目标: 统一研究/风控/交易的指标口径，避免重复实现。

指标模板:

| 字段 | 说明 | 示例 |
| --- | --- | --- |
| metric_id | 指标标识 | `mkt.vwap_1m` |
| expr | 计算表达式 | `sum(price*size)/sum(size)` |
| window | 时间窗口 | `1m` |
| grain | 粒度 | `sym+minute` |
| unit | 单位 | `price` |
| owner | 负责人 | `team:alpha` |
| version | 版本 | `1.2.0` |
| inputs | 依赖数据集 | `ds://market/tick_rt` |

示例（JSON）:

```json
{
  "metric_id": "mkt.vwap_1m",
  "expr": "sum(price*size)/sum(size)",
  "window": "1m",
  "grain": "sym+minute",
  "unit": "price",
  "owner": "team:alpha",
  "version": "1.2.0",
  "inputs": ["ds://market/tick_rt"]
}
```

Notes:

- 指标变更必须走门禁并记录 `version`。
- 语义层指标应映射到 Serving 表或物化视图。

---

## 148. 查询治理与资源限额（建议）

目标: 避免低质量查询拖垮集群，确保 L1 热路径稳定。

治理规则:

- 交互查询必须包含分区列 (`date`/`sym`)。
- 默认加 `limit` 与超时 (`timeout_s`)。
- 禁止跨大表全量 join 与不带条件的全表扫描。

配额策略（示意）:

| 角色 | 并发 | 最大扫描 | 超时 | 备注 |
| --- | --- | --- | --- | --- |
| role:trading | 20 | 2 GB | 5s | 低延迟 |
| role:research | 10 | 20 GB | 60s | 受控 |
| role:external | 5 | 1 GB | 10s | 限流 |

Notes:

- 查询模板化并登记到 `query_catalog`，便于审计与缓存。
- 超限查询自动降级或排队，避免影响关键链路。

---

## 149. 数据产品交付包与自助消费（建议）

交付包构成:

- 数据集契约 (`dataset_contract.json`)
- 示例查询与使用指南 (`README.md`)
- SLA/质量/血缘快照 (`sla_metrics.csv`, `lineage_snapshot.json`)
- 访问申请与权限说明 (`access_guide.md`)

交付清单（建议）:

| 项 | 必须 | 备注 |
| --- | --- | --- |
| contract | yes | 与 `schema.version` 对齐 |
| samples | yes | 覆盖 3-5 个典型查询 |
| sla/quality | yes | 最近 7 天指标 |
| lineage | yes | 输入/输出完整 |
| runbook | optional | Gold 建议强制 |

Notes:

- 自助消费需提供限流与配额参数。
- 交付包版本与数据版本同步升级。

---

## 150. 安全与合规审计报表模板（建议）

审计范围:

- 权限变更 (`access_grant/access_revoke`)
- 数据导出与外部共享
- 高风险查询与异常访问

报表字段（示意）:

| 字段 | 说明 |
| --- | --- |
| report_period | 报表周期 |
| dataset_id | 数据集 |
| access_events | 权限变更次数 |
| export_events | 导出次数 |
| anomalies | 异常访问数 |
| owner | 负责人 |

Notes:

- 月度报表必须进入审计归档与留存策略。
- 高风险数据集建议增加周报频率。

---

## 151. 告警升级与值班协同（模板）

告警分级与响应:

| 级别 | 触发条件示例 | 首响要求 | 升级路径 | 备注 |
| --- | --- | --- | --- | --- |
| P0 | L1 SLA 违约 + 质量失败 | 5 分钟内 | 值班 -> 平台 -> 业务负责人 | 立即止血 |
| P1 | SLA 接近阈值 | 15 分钟内 | 值班 -> 平台 | 观察+缓解 |
| P2 | 低优先级告警 | 60 分钟内 | 值班处理 | 排期修复 |

告警事件（JSON）:

```json
{
  "event_type": "incident_alert",
  "severity": "P0",
  "dataset_id": "ds://market/tick_rt",
  "signals": {"e2e_latency_ms_p99": 6800, "quality_pass": false},
  "ack_sla_min": 5,
  "escalation_chain": ["oncall:data", "oncall:platform", "owner:trading"],
  "ts": "2026-02-10T12:00:00Z"
}
```

跨团队联动交接清单:

- 影响范围与业务影响描述
- 当前状态与临时止血措施
- 需要协助的具体事项与时间窗口
- 下一步计划与负责人

Notes:

- 交接必须记录在 `incident_log`，形成可追溯链路。
- 告警规则与 runbook 阈值保持一致。

---

## 152. 数据产品 SLA 合同与 API 限流策略细则（模板）

SLA 合同（JSON）:

```json
{
  "dataset_id": "ds://market/minute_rt",
  "tier": "gold",
  "availability_sla": "99.9%",
  "freshness_sla_s": 5,
  "latency_p99_ms": 5000,
  "support_window": "trading_hours",
  "degradation_policy": "minute_only",
  "dependencies": ["ds://market/tick_rt"]
}
```

API 限流策略:

| 角色/租户 | sustained_qps | burst_qps | 并发 | 备注 |
| --- | --- | --- | --- | --- |
| role:trading | 200 | 400 | 50 | L1 优先 |
| role:research | 50 | 100 | 20 | 受控 |
| role:external | 20 | 40 | 10 | 强限流 |

限流要点:

- 采用令牌桶或漏桶，按 `tenant_id` + `dataset_id` 计费。
- 超限返回 429 并记录 `rate_limit_event`。
- Gold 数据集必须支持隔离通道，避免被研究查询挤占。

---

## 153. 资产类别差异与交易时段策略（细化示例）

会话示例:

| 资产 | 会话类型 | 示例时段 | trade_date 归属 |
| --- | --- | --- | --- |
| 股票 | 日盘 | 09:30-11:30, 13:00-15:00 | 当日 |
| 期货 | 日盘 | 09:00-11:30, 13:30-15:00 | 当日 |
| 期货 | 夜盘 | 21:00-02:30 | 次日 |
| 期权 | 日盘 | 09:30-15:00 | 当日 |
| 外汇 | 24x5 | 周一-周五连续 | 会话切片 |

策略要点:

- `trade_date` 不应直接由 `event_time` 推断，必须由 `calendar` 映射。
- 夜盘归属需显式规则，避免跨日 bar 错位。
- 半日市与节假日必须在 `calendar` 中标注。

Notes:

- 时段示例为参考口径，最终以交易所日历为准。
- 同一资产类别必须统一 session 切片规则。

---

## 154. 外部数据供应商 SLA 与备援策略（建议）

供应商登记表（示意）:

| vendor | datasets | ingest_mode | sla | backup | notes |
| --- | --- | --- | --- | --- | --- |
| vendor_a | tick/snapshot | 专线/回传 | P99 <= 2s | vendor_b | 双源 |
| vendor_c | 基本面 | FTP | T+1 | local_cache | 批量 |
| vendor_d | 新闻 | API | <= 30m | local_cache | 去重 |

备援原则:

- L1 热路径必须双源或可切换源。
- 供应商 SLA 与内部 SLA 必须映射到 runbook。
- 供应商异常必须写入 `vendor_incident_log`。

---

## 155. 变更影响分析模板（建议）

变更记录字段:

| 字段 | 说明 |
| --- | --- |
| dataset_id | 受影响数据集 |
| change_type | schema/logic/backfill |
| compat | 向后兼容? |
| downstream | 影响的消费方 |
| test_plan | 回归用例 |
| rollback | 回滚路径 |

Checklist:

- 是否影响 L1/L2/L3 SLA?
- 是否影响 PIT 一致性与回放口径?
- 是否需要变更 API 合同与限流策略?
- 是否已完成灰度与双写验证?

Notes:

- 不兼容变更必须升 `schema.version` major。
- 变更完成后更新 data map 与审计事件。

---

## 156. data map 字段字典与必填规则（简版）

| 字段 | 必填 | 说明 | 示例 |
| --- | --- | --- | --- |
| dataset_id | yes | 全局唯一标识 | ds://market/minute_rt |
| owner | yes | 责任团队 | team:data |
| tier | yes | gold/silver/bronze | gold |
| schema.name | yes | 模式名 | minute_rt_v1 |
| schema.version | yes | 版本号 | 1.0.0 |
| partition | yes | 分区策略 | date+sym |
| sla.freshness_s | yes | 新鲜度 | 5 |
| lineage.inputs | no | 上游依赖 | ds://market/tick_rt |
| lifecycle.retention_days | yes | 保留周期 | 180 |
| health.score | no | 健康分 | 95 |

Notes:

- 必填字段缺失视为发布失败。
- `health.*` 为计算字段，禁止人工写入。

---

## 157. 数据质量画像与漂移监测（建议）

目标: 除规则校验外，持续跟踪数据分布变化与异常漂移。

画像指标:

- 完整性: null_ratio、missing_rate
- 一致性: key_uniqueness、referential_integrity
- 时效性: freshness_s、latency_p99
- 分布: mean/std/quantile、PSI/KS

漂移触发（示意）:

| 指标 | 触发阈值 | 处理动作 |
| --- | --- | --- |
| PSI | > 0.2 | 告警 + 进入观察 |
| KS | > 0.1 | 触发回放对比 |
| 关键分位偏移 | > 2x 基线 | 进入隔离区 |

Notes:

- 漂移监测需按交易日/会话分层统计。
- Gold 数据集漂移触发应进入 runbook。

---

## 158. 端到端一致性对账与校验流水线（建议）

对账范围:

- raw vs clean vs feature vs serving
- realtime vs replay (批流一致)
- PIT vs base (口径一致)

对账指标:

- `row_count`、`checksum`、`sum/avg`、`quantile_diff`

对账清单（示意）:

| 检查 | 粒度 | 通过阈值 |
| --- | --- | --- |
| row_count_diff | date+sym | <= 0.1% |
| checksum_diff | date | 0 |
| quantile_diff | date+sym | <= 0.5% |

Notes:

- 对账结果必须写入 `quality_report.json` 与 data map 快照。
- 失败数据进入隔离区并触发回放。

---

## 159. 备份/快照/恢复策略细化（建议）

目标: 按 Tier 定义 RPO/RTO 与恢复演练频率。

策略矩阵:

| Tier | RPO | RTO | 快照频率 | 恢复演练 |
| --- | --- | --- | --- | --- |
| Gold | <= 5 min | <= 60s | 每 15 min | 月度 |
| Silver | <= 1 h | <= 30 min | 每日 | 季度 |
| Bronze | <= 24 h | <= 4 h | 每周 | 半年 |

执行要点:

- 备份覆盖元数据、权限策略与作业配置。
- 恢复演练必须记录 `restore_run_id` 与验证结果。

---

## 160. 流式高可用与订阅切换操作（建议）

关键机制:

- 流表 HA + Raft 复制
- 订阅端维护 `last_offset` 与 `actionName`
- 主节点故障时自动切换并重新订阅

切换流程:

1. 订阅端检测断链/超时。
2. 拉取新 leader 并重建订阅。
3. 从 `last_offset` 回放补齐。
4. 校验 `row_count` 与 `quality_pass`。

Notes:

- 订阅恢复需记录到 `incident_log`。
- 切换过程不得影响 L1 热路径资源池。

---

## 161. 数据导出与共享合规网关（建议）

目标: 控制数据外发风险，确保审计闭环。

控制点:

- 按 `governance.classification` 定义导出级别。
- 外部共享必须走审批与脱敏策略。
- 导出必须记录 `export_event` 与 `result_uri`。

导出事件模板（JSON）:

```json
{
  "event_type": "data_export",
  "dataset_id": "ds://fundamental/finance_quarterly",
  "owner": "team:data",
  "classification": "confidential",
  "mask_policy": "v2.1",
  "approved_by": "owner:security",
  "result_uri": "oss://export/finance_20260210",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- 任何外发必须可追溯到审批与策略版本。
- 导出数据集建议附带只读快照与 checksum。

---

## 162. 平台治理 KPI 与经营指标（建议）

治理 KPI:

| 指标 | 含义 | 目标 |
| --- | --- | --- |
| gold_sla_pass_rate | Gold 数据集 SLA 达标率 | >= 99% |
| quality_gate_pass | 质量门禁通过率 | >= 98% |
| replay_success_rate | 回放成功率 | >= 95% |
| cost_per_dataset | 单数据集月度成本 | 持续下降 |
| incident_mttr | 平均恢复时间 | <= 30 min |

落地建议:

- KPI 与 data map health 关联，形成统一视图。
- 管理层看板只展示关键 KPI，运维看板保留明细。

---

## 163. 特征仓库与模型监控闭环（建议）

目标: 保障在线/离线特征一致性与模型稳定性。

特征仓库元数据（建议）:

| 字段 | 说明 | 示例 |
| --- | --- | --- |
| feature_id | 特征标识 | feat_vwap_1m |
| expr | 计算表达式 | vwap(price, size) |
| window | 窗口 | 1m |
| owner | 负责人 | team:alpha |
| version | 版本 | 2.1.0 |
| ttl | 在线保留 | 30d |
| inputs | 上游依赖 | ds://market/tick_rt |

监控维度:

- online/offline parity: 线上与离线特征分布差异
- training/serving skew: 训练与线上分布偏差
- label delay: 标签到达延迟与缺口

漂移阈值（示意）:

| 指标 | 阈值 | 动作 |
| --- | --- | --- |
| PSI | > 0.2 | 告警 |
| KS | > 0.1 | 触发回放对比 |
| parity_diff | > 1% | 阻断发布 |

Notes:

- 特征版本与 `schema.version` 绑定，回测可复现。
- 线上特征回填必须记录 `feature_run_id`。

---

## 164. 回测追溯与实验管理（建议）

目标: 让研究结果可复现、可审计、可回滚。

实验元数据:

| 字段 | 说明 | 示例 |
| --- | --- | --- |
| experiment_id | 实验编号 | exp_20260210_001 |
| dataset_version | 数据版本 | minute_rt_v1@1.0.0 |
| feature_version | 特征版本 | feat_set_v3 |
| code_commit | 代码版本 | git:abcd123 |
| as_of_time | 回测锚点 | 2026-02-10 20:00 |
| result_uri | 结果位置 | oss://exp/exp_001 |

回测产出（建议）:

- `metrics.json` (收益/回撤/胜率)
- `positions.parquet`
- `signals.parquet`
- `data_lineage.json`

Notes:

- 实验结果必须绑定 `schema.version` 与 `as_of_time`。
- 高影响策略上线前必须完成复现实验。

---

## 165. 跨市场/跨时区交易日切片与合约滚动（建议）

目标: 统一多市场交易日与期货连续合约口径。

建议表:

- `calendar`(trade_date, exch, tz, session_start, session_end)
- `contract_roll`(underlying, roll_date, front, next, rule)

滚动规则（示意）:

| 资产 | 规则 | 备注 |
| --- | --- | --- |
| IF | 到期前 N 日换月 | N=5 |
| CU | 交易量切换 | 成交量占比 > 60% |
| FX | 无滚动 | 连续报价 |

Notes:

- `roll_date` 与 `trade_date` 统一由 `calendar` 控制。
- 连续合约必须保存原合约字段，保证回测可追溯。

---

## 166. 事件驱动治理编排（建议）

目标: 用事件驱动自动化治理动作，减少人工干预。

事件类型:

- `quality_fail`, `sla_breach`, `schema_change`, `backfill_done`
- `access_grant`, `access_revoke`, `data_export`

规则示例:

| 事件 | 条件 | 动作 |
| --- | --- | --- |
| quality_fail | Gold 数据集 | 阻断发布 + 通知 |
| sla_breach | P0 | 触发降级 + 回放 |
| schema_change | major | 冻结发布 + 回滚 |

动作模板（JSON）:

```json
{
  "event_type": "quality_fail",
  "dataset_id": "ds://market/minute_rt",
  "action": ["block_publish", "notify:oncall", "start_backfill"],
  "runbook_id": "rbk_l1_hotpath_001",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- 规则必须与门禁、runbook、SLA 口径一致。
- 自动化动作需保留审计轨迹与回滚路径。

---

## 167. 租户接入与权限开通流程（建议）

接入流程:

1. 租户登记: `tenant_id`, `cost_center`, `owner`。
2. 数据集申请: 明确 `dataset_id` 与使用场景。
3. 权限审批: 角色范围 + 字段级策略。
4. 访问验证: 样例查询与 SLA 验证。
5. 合规备案: 审计事件落库。

必备材料:

- `access_request.md`（用途、范围、时效）
- `role_matrix.csv`（角色与字段）
- `approval_record.json`（审批链路）

Notes:

- 申请与审批必须可追溯，避免口头授权。
- 超过 90 天未使用的权限自动回收。

---

## 168. SLA/SLI 指标采集与仪表板模板（建议）

指标清单:

| 指标 | 采集点 | 统计窗口 | 说明 |
| --- | --- | --- | --- |
| e2e_latency_ms_p99 | publish | 5m | L1 端到端 |
| freshness_s | data map | 5m | 新鲜度 |
| quality_pass | gate | 1h | 质量门禁 |
| patch_backlog_rows | patch | 5m | 回补积压 |
| pit_gap_count | audit | 1d | PIT 缺口 |

仪表板分区:

- L1 热路径面板: 延迟/新鲜度/回补。
- L2/L3 面板: 质量/成本/使用度量。
- 租户面板: QPS/费用/超限次数。

Notes:

- 指标必须统一命名，避免跨系统重复口径。
- 仪表板只读访问，编辑需审批。

---

## 169. Schema Registry 与数据合同校验流程（建议）

流程:

1. 提交 `schema.json` 与合同变更说明。
2. 自动校验兼容性 (backward/forward)。
3. 生成 `schema.version` 并写入 registry。
4. 发布前运行合同比对与样例查询校验。

合同示例（JSON）:

```json
{
  "dataset_id": "ds://market/minute_rt",
  "schema": {"name": "minute_rt_v1", "version": "1.1.0"},
  "fields": ["ts", "sym", "open", "high", "low", "close", "volume"],
  "compatibility": "backward"
}
```

Notes:

- 不兼容变更必须升 `schema.version` major。
- 合同校验失败必须阻断发布。

---

## 170. data map 更新与血缘同步机制（建议）

触发机制:

- 数据集发布完成后自动刷新 data map。
- 回放/修订任务结束后触发 lineage 更新。
- 权限变更或租户新增触发访问范围更新。

同步频率:

| 类型 | 频率 | 备注 |
| --- | --- | --- |
| metadata | 实时/准实时 | 事件驱动 |
| lineage | 每日 | 可补齐 |
| health | 5m | 监控驱动 |

Notes:

- data map 更新必须保留版本历史。
- lineage 变更需关联事件 `event_id`。

---

## 171. 故障注入与混沌演练（建议）

目标: 在可控范围内验证 HA、回放、降级与恢复能力。

演练场景（示意）:

| 场景 | 影响 | 验收 |
| --- | --- | --- |
| compute 节点宕机 | 查询抖动 | RTO <= 60s |
| 流订阅断链 | L1 延迟上升 | 自动重连 + 回补 |
| DFS 磁盘满 | 写入失败 | 告警 + 快速扩容 |
| 网络延迟抖动 | watermark 延迟 | 降级输出稳定 |
| schema 错配 | 发布失败 | 门禁阻断 |

演练记录模板（JSON）:

```json
{
  "drill_id": "chaos_20260210_001",
  "scenario": "stream_disconnect",
  "start_ts": "2026-02-10T10:00:00Z",
  "end_ts": "2026-02-10T10:12:00Z",
  "impact": "e2e_latency_p99 +1.8s",
  "rto_s": 55,
  "result": "pass",
  "notes": "auto_reconnect ok, patch backlog cleared"
}
```

Notes:

- 演练必须覆盖高峰与低峰两个时段。
- 演练结果进入 runbook 与审计仓库。

---

## 172. 数据服务缓存与近线计算（建议）

目标: 将热点查询从实时链路剥离，稳定 P95/P99。

缓存层级:

- L1 热缓存: 内存表/compute 节点本地
- L2 近线缓存: 物化视图/预聚合表
- L3 冷缓存: Parquet/对象存储

缓存策略（示意）:

| 数据集 | cache_ttl_s | cache_key | 失效策略 |
| --- | --- | --- | --- |
| minute_rt | 60 | date+sym | 定期刷新 |
| snapshot_rt | 5 | sym | 写入触发 |
| factor_daily | 3600 | date+sym | 批量更新 |

Notes:

- 缓存策略必须写入数据产品契约。
- 缓存命中率与 SLA 共同纳入 KPI。

---

## 173. 平台安全基线与权限审计自动化（建议）

安全基线:

- SSO + MFA 强制启用
- 最小权限 + 角色分级
- TLS/加密存储开启
- 密钥轮换与证书过期告警

审计自动化:

- 每日导出 `access_grant/access_revoke` 汇总
- 高权限变更需二次审批
- 外部导出必须记录 `export_event`

检查清单（示意）:

| 检查项 | 周期 | 动作 |
| --- | --- | --- |
| 特权角色变更 | 日 | 审批复核 |
| 过期权限 | 周 | 自动回收 |
| 外部导出 | 日 | 审计归档 |

Notes:

- 安全基线与 `governance.classification` 绑定。
- 审计脚本纳入作业编排与门禁。

---

## 174. 异常检测与自愈策略（建议）

目标: 通过自动化闭环降低 MTTR 与人工干预。

检测信号:

- `e2e_latency_ms_p99`, `backlog_rows`, `write_error_rate`
- `quality_pass`, `pit_gap_count`, `sub_error_rate`

自愈动作（示意）:

| 触发 | 动作 | 保护 |
| --- | --- | --- |
| backlog 激增 | 暂停发布 + patch | 记录审计 |
| 订阅断链 | 自动重连 | 最大重试 3 |
| 写入失败 | 切换节点 | 5 min 内告警 |

Notes:

- 所有自愈动作必须生成 `incident_log` 事件。
- 自愈失败需自动升级为人工值班处理。

---

## 175. 跨集群/跨地域与数据主权策略（建议）

目标: 满足数据主权与多地域业务的高可用需求。

策略要点:

- 单写多读: 主集群写入，跨地域只读订阅。
- 关键表异步复制，避免双写冲突。
- 区域隔离: 敏感数据不得跨域同步。
- 灾备切换: 只在故障情况下提升只读到可写。

同步方式（示意）:

| 场景 | 方式 | 备注 |
| --- | --- | --- |
| 低延迟 | 跨集群订阅 | 保持流一致 |
| 历史同步 | 批量导出/导入 | 夜间窗口 |
| 合规隔离 | 脱敏同步 | 视图层输出 |

Notes:

- 数据主权以 `governance.classification` 与 `governance.region` 标签驱动。
- 跨域同步必须记录 `export_event` 与 `replication_log`。

---

## 176. 平台价值度量与 ROI 评估（建议）

目标: 量化平台投入与收益，支撑持续建设。

核心指标:

- 研究效率: 回测周期缩短比例、实验并发数
- 生产稳定性: SLA 达标率、MTTR
- 成本控制: 单数据集成本、存储压缩率
- 业务产出: 新因子上线数量、策略收益贡献

ROI 公式（示意）:

- `roi = (新增收益 - 平台成本) / 平台成本`

评估节奏:

- 月度: SLA/成本/使用度量
- 季度: 研究效率与收益贡献

Notes:

- ROI 评估需绑定 `ownership.team` 与数据产品层级。
- 低 ROI 数据集进入降级/归档评估。

---

## 177. 平台产品化与自助式门户（建议）

目标: 降低接入成本，提高数据消费效率。

门户能力:

- 数据集搜索与分级展示 (gold/silver/bronze)
- 自助申请与审批流程
- SLA/质量/血缘可视化
- 使用度量与成本提示

自助流程（示意）:

1. 检索 `dataset_id` 与查看契约
2. 提交访问申请并选择角色
3. 审批后生成 API/订阅凭证
4. 自助获取示例查询与限流信息

Notes:

- 门户必须与 data map 与权限系统同步。
- 访问与消费行为需进入审计与计费体系。

---

## 178. 数据保留、删除与法律保全（建议）

生命周期状态:

| 状态 | 触发 | 允许操作 | 备注 |
| --- | --- | --- | --- |
| active | 正常生产 | 读写 | 默认 |
| archived | 归档完成 | 只读 | 冷存 |
| legal_hold | 法务保全 | 只读 | 禁止删除 |
| purge_pending | 删除审批通过 | 只读 | 等待执行 |
| purged | 删除完成 | 禁止访问 | 仅留审计 |

删除流程:

1. 提交删除申请与合规审批。
2. 校验 legal_hold 标记与依赖关系。
3. 执行删除并生成 `purge_report.json`。
4. 更新 data map 与审计事件。

Notes:

- 法务保全优先级最高，禁止绕过。
- 删除必须在低峰窗口执行并有回滚方案。

---

## 179. 数据泄露与合规事件响应（建议）

处置流程:

1. 发现: 异常访问/导出/共享告警。
2. 止血: 立即撤销权限与冻结出口。
3. 评估: 影响范围、数据级别、波及租户。
4. 通报: 合规/法务/业务负责人。
5. 复盘: 根因分析与整改计划。

必备证据:

- `access_log.csv`
- `export_event.json`
- `incident_timeline.md`

Notes:

- 高敏数据必须在 24 小时内完成初步通报。
- 所有处置动作需记录 `incident_id`。

---

## 180. 发布冻结与变更窗口（建议）

变更窗口:

| 窗口 | 说明 | 允许变更 |
| --- | --- | --- |
| 交易前 | 开盘前 30m | 仅紧急修复 |
| 交易中 | 交易时段 | 禁止生产变更 |
| 交易后 | 收盘后 30m | 常规发布 |
| 周末 | 非交易日 | 大版本升级 |

紧急变更:

- 需明确 `incident_id` 与回滚窗口。
- 仅允许 L1 热路径必要修复。

---

## 181. 关键链路依赖清单与演练（建议）

依赖清单字段:

| 字段 | 说明 |
| --- | --- |
| dataset_id | 关键数据集 |
| upstream | 上游依赖 |
| downstream | 关键消费方 |
| tier | gold/silver/bronze |
| rto/rpo | 恢复目标 |

演练建议:

- 每季度进行关键链路断流演练。
- 演练结果进入 runbook 与审计。

Notes:

- 关键链路默认按 gold 数据集定义。
- 依赖变化必须同步 data map lineage。

---

## 182. 数据合同测试套件与 CI 门禁（建议）

目标: 在发布前验证契约、质量与兼容性，避免上线后破坏下游。

测试范围:

| 类型 | 内容 | 产出 |
| --- | --- | --- |
| schema | 字段变更/兼容性 | `schema_diff.json` |
| quality | 行数/空值/唯一性 | `quality_report.json` |
| sla | 新鲜度/延迟 | `sla_metrics.csv` |
| contract | API/字段契约 | `contract_check.md` |

门禁规则:

- `schema.version` 变更必须通过兼容性校验。
- Gold 数据集质量门禁失败直接阻断发布。
- SLA 证据包需覆盖交易高峰窗口。

Notes:

- 测试套件与 runbook 口径保持一致。
- 结果必须写入 data map 版本历史。

---

## 183. 数据产品退役与替换流程（建议）

退役流程:

1. 标记 `deprecated=true`，发布公告与替代方案。
2. 进入过渡期，双写/兼容期内保留旧版本。
3. 过渡期结束后冻结写入并关闭对外服务。
4. 归档/删除并更新 data map 与审计事件。

过渡期建议:

| Tier | 过渡期 | 备注 |
| --- | --- | --- |
| Gold | >= 90 天 | 强制对外通知 |
| Silver | >= 60 天 | 可按业务协商 |
| Bronze | >= 30 天 | 内部告知 |

Notes:

- 退役必须附带替代数据集与迁移指南。
- 退役完成后触发成本回收与资源释放。

---

## 184. 访问凭证与密钥生命周期管理（建议）

管理要点:

- 统一由凭证服务签发，绑定 `tenant_id` 与 `role`。
- 默认 90 天轮换，紧急情况下可强制撤销。
- 权限收敛: 最小权限与按需授权。

事件字段（示意）:

| 字段 | 说明 |
| --- | --- |
| credential_id | 凭证编号 |
| subject | 账户/服务 |
| issued_at | 签发时间 |
| expires_at | 过期时间 |
| revoked_at | 撤销时间 |

Notes:

- 所有凭证变更必须进入审计日志。
- 生产环境禁止共享凭证。

---

## 185. 需求与问题池治理（建议）

流程:

1. 统一入口收集需求/缺陷（service desk）。
2. 归类为 data/product/platform/governance。
3. 评审排期并给出 SLA。
4. 交付后回收反馈并归档。

SLA 建议:

| 类型 | 响应 | 交付 |
| --- | --- | --- |
| P1 缺陷 | 4h | 3d |
| P2 需求 | 2d | 2-4 周 |
| P3 优化 | 5d | 4-8 周 |

Notes:

- 需求必须绑定 `dataset_id` 与 `owner`。
- 交付结果写入 data map 变更记录。

---

## 186. 成本异常检测与预算告警（建议）

监控指标:

- `storage_gb_month` 突增
- `cpu_core_hours` 持续超标
- `egress_gb` 非常规上升

告警策略:

| 级别 | 条件 | 动作 |
| --- | --- | --- |
| warn | 连续 3 天超预算 10% | 通知 owner |
| alert | 连续 7 天超预算 20% | 限流 + 复核 |
| critical | 单日超预算 50% | 降级 + 审计 |

Notes:

- 成本告警必须关联 `cost_center` 与 `ownership.team`。
- 预算调整需审批并留档。

---

## 187. 负载分类与资源调度策略（建议）

负载分类:

| 类型 | 目标 | 资源池 | 备注 |
| --- | --- | --- | --- |
| L1 热路径 | 低延迟 | hot | 禁止共享 |
| L2 批处理 | 高吞吐 | batch | 夜间优先 |
| 研究查询 | 灵活 | adhoc | 配额限制 |
| 回放/补齐 | 一致性 | patch | 受控 |

调度原则:

- L1 资源固定预留，禁止被批处理挤占。
- 批处理与回放必须有时间窗与并发上限。
- 研究查询超过配额自动降级或排队。

---

## 188. 变更公告与订阅者确认（建议）

目标: 将变更影响透明化，避免下游被动中断。

公告内容:

- 变更类型（schema/logic/SLA）
- 影响范围与替代方案
- 过渡期与回滚窗口
- 验收指标与计划

订阅者确认:

| 步骤 | 说明 |
| --- | --- |
| notice | 发布公告与截止日期 |
| ack | 订阅者确认接收 |
| test | 下游回归与验证 |
| go | 生产切换 |

Notes:

- Gold 数据集必须强制确认，否则不得发布。
- 确认记录进入 `change_log` 与审计事件。

---

## 189. 灰度发布与双写策略（建议）

灰度策略:

- 先小范围租户/团队试用，逐步扩大。
- 关键指标稳定后再切全量。

双写建议:

| 场景 | 双写目标 | 退出条件 |
| --- | --- | --- |
| schema 变更 | old + new | 下游验证通过 |
| 逻辑修订 | old + new | diff <= 阈值 |
| 引擎升级 | old + new | 7 天稳定 |

Notes:

- 双写期间必须记录 `run_id` 与 `schema.version`。
- 双写成本需纳入预算评估。

---

## 190. 数据产品分层升级与降级规则（建议）

升级条件:

- SLA 达标率 >= 99%
- 质量门禁连续 30 天通过
- lineage 完整度 >= 95%

降级条件:

- SLA 连续 7 天未达标
- 质量门禁连续失败 3 次
- 成本超预算且无业务理由

Notes:

- 升级/降级必须在 data map 中记录原因与版本。
- 降级需同步下游消费方与限流策略。

---

## 191. 跨团队共享与责任共担协议（建议）

共享原则:

- 明确 `owner` 与 `steward` 责任人。
- 下游消费需接受 SLA 与限流约束。

协议要素:

| 要素 | 说明 |
| --- | --- |
| scope | 共享范围与用途 |
| sla | 目标与例外 |
| cost | 成本分摊 |
| support | 支持窗口 |
| exit | 退出与退役 |

Notes:

- 共享协议需绑定 `dataset_id` 与 `tenant_id`。
- 违约需触发降级或暂停共享。

---

## 192. 紧急访问与 Break-Glass 策略（建议）

适用场景:

- 生产故障需要临时访问
- 合规调查与审计取证

流程:

1. 申请紧急访问并记录 `incident_id`。
2. 限时授予最小权限。
3. 事件结束后立即撤销并复盘。

Notes:

- 全量访问必须自动告警。
- 所有 break-glass 事件必须归档与复盘。

---

## 193. 错误预算与燃尽速率监控（建议）

目标: 用错误预算控制稳定性投入，避免过度或不足。

预算计算（示意）:

- `error_budget = 1 - availability_sla`
- `burn_rate = consumed_budget / elapsed_budget`

阈值建议:

| burn_rate | 动作 |
| --- | --- |
| < 1.0 | 正常 |
| 1.0-2.0 | 提醒 + 排查 |
| > 2.0 | 冻结非紧急发布 |

Notes:

- L1/L2/L3 预算分别计算，避免相互稀释。
- 预算数据必须来自同一口径指标源。

---

## 194. 血缘覆盖率与完整性校验（建议）

覆盖率指标:

| 指标 | 含义 | 目标 |
| --- | --- | --- |
| lineage.coverage_pct | 具备 lineage 的数据集占比 | >= 95% |
| lineage.refresh.lag_s | 血缘刷新延迟 | <= SLA |
| lineage.orphan_count | 无上游/下游边 | 0 |

校验流程:

1. 发布后自动生成 lineage snapshot。
2. 校验 inputs/outputs 是否完整。
3. 对 orphan 节点出具修复任务。

Notes:

- Gold 数据集必须 100% 覆盖。
- 血缘变更必须关联事件 `event_id`。

---

## 195. data map 变更审计与回滚（建议）

变更记录字段:

| 字段 | 说明 |
| --- | --- |
| change_id | 变更编号 |
| dataset_id | 受影响对象 |
| change_type | schema/owner/tier/sla |
| operator | 执行人 |
| ts | 变更时间 |

回滚策略:

- 关键字段（tier/sla/owner）必须支持回滚。
- 回滚后自动触发 health 重算与审计事件。

Notes:

- 变更记录必须不可篡改。
- data map 版本与审计日志双写。

---

## 196. 数据导出审批与出口白名单（建议）

审批要求:

- 外部导出必须关联 `export_request_id`。
- 高敏数据需二级审批与脱敏策略。

出口控制:

| 控制项 | 说明 |
| --- | --- |
| allowlist | 允许的目标域/账号 |
| rate_limit | 导出速率限制 |
| dlp_scan | 导出前敏感扫描 |

Notes:

- 导出事件必须写入 `export_event`。
- 违规导出直接触发合规事件响应（见第 179 节）。

---

## 197. 脱敏共享与最小化原则（建议）

共享原则:

- 只共享必要字段，默认最小化。
- 共享数据需移除可逆标识。

脱敏方式:

| 类型 | 方法 |
| --- | --- |
| 数值 | rounding/bucketing |
| 标识 | tokenization/hash |
| 文本 | mask/redact |

Notes:

- 脱敏策略必须版本化并留审计。
- 外部共享需绑定数据合同与用途说明。

---

## 198. 采样与测试数据集构建（建议）

目标: 支撑开发/测试/回归而不泄露生产数据。

策略:

- 采样比例固定并可追溯。
- 覆盖多市场与异常场景。
- 测试集与生产 schema 保持一致。

产物:

- `sample_manifest.json`
- `sample_quality_report.json`

Notes:

- 测试数据不得回流生产。
- 样本更新需走变更流程。

---

## 199. API/SDK 版本兼容与迁移策略（建议）

策略:

- 主版本变更必须提供迁移指南与示例。
- 保持至少 2 个主版本并行支持期。

支持窗口:

| 版本类型 | 支持期 |
| --- | --- |
| major | >= 12 个月 |
| minor | >= 6 个月 |
| patch | >= 3 个月 |

Notes:

- 过期版本必须明确下线日期。
- 版本策略需与数据合同同步。

---

## 200. 审计留存与不可变日志（建议）

留存要求:

| 日志 | 最短留存 |
| --- | --- |
| access_log | >= 1 年 |
| export_event | >= 2 年 |
| change_log | >= 2 年 |
| incident_log | >= 3 年 |

不可变要求:

- 使用 WORM/对象锁或追加写存储。
- 定期校验哈希与完整性。

Notes:

- 合规要求优先于成本优化。
- 留存策略必须写入 data map 生命周期字段。

---

## 201. 交付物清单与归档（收尾）

交付物清单:

- 架构与方案: 参考架构、分区/引擎策略
- 数据模型: schema/DDL/版本记录
- 运维手册: runbook、值班与演练记录
- 监控看板: SLA/质量/成本/使用度量
- 变更记录: release_notes、回滚与门禁记录

归档规范:

- 所有交付物必须带 `version` 与 `owner`。
- 统一归档到 `docs/research` 与对象存储路径。

---

## 202. 终版验收与阶段结题（收尾）

结题门槛:

- L1/L2/L3 SLA 达标并覆盖关键交易时段
- 质量门禁与 PIT 对账通过
- 演练与回滚流程完成并留档

签署角色:

- 平台负责人、数据负责人、业务负责人、安全合规

Notes:

- 未达标必须进入整改闭环。
- 结题版本号需同步到 data map。

---

## 203. 持续运营节奏与优化计划（收尾）

节奏建议:

- 周: SLA/质量复盘
- 月: 成本与容量评估
- 季: 架构优化与功能评估

优化来源:

- 慢查询与热点分区复盘
- 业务需求变化与新资产支持

---

## 204. 知识库与责任交接（收尾）

交接清单:

- oncall 值班表与升级链路
- 关键 runbook 与演练记录
- 变更与事故复盘材料

Notes:

- 交接完成后需确认负责人更新。
- 知识库必须定期回顾与更新。

---

## 205. 下一步规划（建议）

阶段划分:

| 阶段 | 时间 | 重点任务 | 交付物 |
| --- | --- | --- | --- |
| Phase 0 | 0-4 周 | 统一指标口径与 data map 字段 | 指标清单 + 基线看板 |
| Phase 1 | 4-8 周 | SLA/质量门禁上线 | 门禁规则 + 证据包 |
| Phase 2 | 8-12 周 | 回放/补齐与演练固化 | 回放模板 + 演练记录 |
| Phase 3 | 3-6 月 | 成本归因与多租户治理 | 计费模型 + 权限流程 |
| Phase 4 | 6-12 月 | 产品化与自助能力 | 门户 + 订阅者治理 |

Notes:

- 每阶段都必须有可验证交付物与验收指标。
- 规划默认以 L1 热路径优先，L2/L3 递进扩展。

---

## 206. 阶段验收与里程碑指标（补充）

验收指标（示意）:

| 阶段 | 关键指标 | 门槛 |
| --- | --- | --- |
| Phase 0 | data map 字段完整率 | >= 95% |
| Phase 1 | Gold SLA 达标率 | >= 99% |
| Phase 2 | 回放成功率 | >= 95% |
| Phase 3 | 成本异常自动告警覆盖 | >= 90% |
| Phase 4 | 自助消费覆盖率 | >= 70% |

Notes:

- 门槛需按资产类别和交易时段微调。
- 未达标阶段不得进入下一阶段。

---

## 207. 关键风险与缓解清单（补充）

| 风险 | 影响 | 缓解 |
| --- | --- | --- |
| 上游延迟波动 | L1 SLA 违约 | 双源 + 降级策略 |
| 元数据漂移 | 治理失效 | 强制门禁 + 审计 |
| 治理执行流于形式 | 质量不稳定 | 事件驱动门禁 |
| 成本失控 | 预算超支 | 配额 + 成本告警 |

Notes:

- 风险清单需每季度复盘与更新。
- 重大风险必须绑定 owner 与关闭时间。

---

## 208. 资源与预算节奏（建议）

原则:

- 先保障 L1 热路径资源，再扩展 L2/L3。
- 预算增量优先用于高 ROI 数据集与核心业务线。

节奏建议:

| 周期 | 动作 | 目标 |
| --- | --- | --- |
| 月度 | 容量评估 | 预测下月峰值 |
| 季度 | 成本复盘 | 回收低价值资源 |
| 年度 | 架构升级 | 支撑新增资产 |

Notes:

- 预算调整必须走审批与审计。
- 资源调度策略与成本归因绑定执行。

---

## 209. 沟通机制与例会节奏（建议）

会议建议:

- 周会: SLA/质量/故障复盘
- 双周: 需求池评审与排期
- 月度: 成本/容量与平台路线
- 季度: 架构与治理升级评审

Notes:

- 会议结论必须产出行动项与负责人。
- 关键决议需同步到 data map 变更记录。

---

## 210. 能力建设与培训路径（建议）

培训方向:

- 数据合同与 schema 版本管理
- L1 热路径运维与回放演练
- data map 与 lineage 使用

交付形式:

- 录屏 + 演练手册
- 实操演练 + 认证

Notes:

- 新成员入职 30 天内完成基础培训。
- 培训结果纳入审计与 KPI。

---

## 211. Phase 2 Pilot 上线清单（收敛版）

目标: 小规模生产验证，覆盖核心 SLA 与治理链路。

上线清单:

- 环境: Dev/Staging/Prod 分离，资源池隔离。
- 权限: 角色/字段级策略生效，审计事件落库。
- 数据: schema/version 固化，分区与引擎模板确定。
- SLA: L1/L2 达标 + 可观测，异常告警可闭环。
- 可靠性: HA/回放/回滚演练通过。
- 运行: Runbook/值班/升级路径就绪。

验收门槛:

- L1 P99 <= 5s，质量门禁通过。
- PIT 缺口为 0，回放一致可复现。
- 监控看板与告警路由验证通过。

---

## 212. Phase 2 Pilot 必备配置模板（简版）

配置维度（示意）:

```yaml
environment:
  pools: [l1_hot, l2_warm, batch]
  isolation: true
data:
  schema_version: "1.0.0"
  partition: "date+sym"
  engine: "TSDB/OLAP/PKEY"
sla:
  l1_p99_s: 5
  l2_freshness_s: 900
quality:
  gate: true
  pit_gap_count: 0
observability:
  metrics: [e2e_latency_p99, freshness_s, backlog_rows]
  alerts: [p0, p1]
security:
  sso: true
  mfa: true
  audit: true
```

Notes:

- 配置模板必须绑定 `dataset_id` 与 `schema.version`。
- Pilot 期间所有配置变更需灰度与回滚路径。

---


## References

- N/A
