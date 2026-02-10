# 04 Performance And Cost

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
