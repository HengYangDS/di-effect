# 06 SLA And Supplier Management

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
