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
