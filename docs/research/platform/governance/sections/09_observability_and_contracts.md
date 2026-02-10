# 09 Observability And Contracts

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
