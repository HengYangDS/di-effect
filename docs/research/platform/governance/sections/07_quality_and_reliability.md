# 07 Quality And Reliability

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
