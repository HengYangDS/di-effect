# 05 Isolation And Ops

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
