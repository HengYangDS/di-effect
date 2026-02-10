# 09 Ops Foundation

## 56. POC 证据包模板（建议）

### 56.1 证据清单

- `sla_metrics.csv`: L1/L2/L3 延迟与吞吐指标。
- `health_snapshot.json`: 数据地图健康快照（含健康字段）。
- `backfill_report.json`: 回补窗口与对账结果。
- `lineage_snapshot.json`: lineage 输出快照。
- `ops_drill.md`: HA 切换与故障演练记录。

### 56.2 证据包摘要模板（JSON）

```json
{
  "run_id": "poc_2026_02_10",
  "window": "2026-02-01/2026-02-10",
  "datasets": ["ds://market/minute_rt", "ds://market/minute_pit"],
  "sla": {
    "p99_e2e_s": 4.8,
    "p99_publish_delay_s": 4.6,
    "patch_backlog_rows": 80000
  },
  "consistency": {
    "pit_diff_pct": 0.3,
    "replay_idempotent": true
  },
  "reliability": {
    "availability_pct": 99.92,
    "rto_s": 45
  },
  "notes": ["pass", "ready for pilot"]
}
```

---


## 57. 订阅与容错模板（流式运营）

### 57.1 订阅策略

- 为每个订阅设置明确的 `actionName`，用于重复订阅与恢复识别。
- 批量模式优先 (`msgAsTable=true`)，降低回调开销。
- 订阅逻辑与落库逻辑解耦，避免阻塞订阅线程。

### 57.2 幂等与去重

- 以 `seq`/`trade_id`/`order_id` 作为幂等键。
- 关键链路写入前先执行去重检查或幂等更新。

### 57.3 恢复策略

- 记录最后处理的 `ts/seq`，重启时从该位置回放。
- 对于延迟或乱序数据，进入 patch 通路统一回补。

### 57.4 运行监控

- 使用 `getStreamingStat` 监控 backlog 与订阅吞吐。
- 设置延迟阈值告警，避免积压失控。

---


## 58. 回补与修复（Patch/Backfill）

### 58.1 核心原则

- 实时链路输出 L1，延迟/乱序进入 patch 表。
- patch 表与 base 表合并视图用于下游消费。

### 58.2 回补模式

- 按时间窗口回放历史数据，重新计算指标或因子。
- 使用历史回放能力对齐实时逻辑，确保一致性。

---


## 59. PIT/CDC 方案模板（设计要点）

### 59.1 PIT 表设计

- 明确 `as_of_date`/`snapshot_date` 分区列。
- 记录变更版本、变更时间与来源系统。

### 59.2 CDC 与状态表

- 使用 PKEY 表保存当前态。
- 定期快照至 OLAP 形成历史视图。

### 59.3 PIT as-of 查询模板（示意）

```sql
asof_ts = timestamp("2026.02.10 09:35:00")
select * from minute_pit
where asof_ts >= valid_from and asof_ts < valid_to
```

Notes:

- `valid_from/valid_to` 由 PIT/CDC 产出。
- 若存在 patch 回补，优先读取 PIT 视图而非 base 表。

---


## 60. 关键查询优化模板

### 60.1 分区裁剪优先

- 查询必须包含 `date` 与 `sym` 等分区列。
- 避免跨分区全量扫描。

### 60.2 典型优化路径

- 成交/报价对齐使用 `aj`。
- 滚动窗口计算使用 `moving` 类函数。

---


## 61. 性能与可靠性调优清单（简版）

- 分区设计以访问模式优先，避免过细分区。
- 关键实时链路与批处理任务隔离。
- compute node 承担高并发查询与流计算。
- 监控流延迟、backlog 与资源水位。

---
