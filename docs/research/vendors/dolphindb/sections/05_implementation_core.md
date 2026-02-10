# 05 Implementation Core

## 25. 实施与治理落地清单（可执行版本）

### 25.1 设计阶段

- 目标版本与 License 范围确认
- 数据域建模与分区策略冻结
- SLO/SLA 指标设定

### 25.2 工程落地

- 集群部署与节点规划
- 数据导入与清洗流水线
- 流引擎与批作业调度

### 25.3 生产化

- 监控与告警
- 备份与恢复演练
- 版本升级与回滚演练

---


## 26. 参考实现蓝图（从架构到流水线）

### 26.1 集群分层

- 控制平面: controller HA, agent 常驻
- 数据平面: data node 负责 DFS 分区与重计算
- 计算平面: compute node 负责高并发查询与流计算
- 任务平面: batch worker pool 隔离长任务

### 26.2 典型流水线

- Ingest: 外部源 -> 插件/接口 -> Raw Zone
- Clean: schema 统一 -> Clean Zone
- Feature: 批处理回算 + 流式实时 -> Feature Zone
- Serving: API/订阅 -> 策略与风控消费

### 26.3 实时与离线协同

- 实时链路用于信号与监控
- 离线链路用于回测与验证
- 通过历史回放确保批流一致

---


## 27. 观测与告警体系（最小可用集）

### 27.1 系统指标

- CPU, RAM, disk IO, network
- DFS chunk 复制与节点可用性

### 27.2 流计算指标

- end-to-end lag
- backlog size
- 订阅成功率与断链次数

### 27.3 查询指标

- P50/P95/P99 延迟
- 并发数与队列长度
- 慢查询与全表扫描比例

### 27.4 告警建议

- 流延迟超阈值
- 复制副本不足
- 关键任务失败或重试过多

### 27.5 指标命名建议（对齐）

| 指标 | 说明 | 备注 |
| --- | --- | --- |
| `hot.e2e_latency_ms` | 热路径端到端 P99 | L1 关键指标 |
| `hot.minute_publish_delay_ms` | minute 发布延迟 | L1 关键指标 |
| `patch.backlog_rows` | patch backlog | 与阈值联动 |
| `data.freshness.s` | 数据新鲜度 | 与 SLA 对齐 |
| `quality.pass` | 质量门禁 | 失败即阻断 |
| `pit.gap.count` | PIT 缺口 | 必须为 0 |

Notes:

- 指标为 signals，不应作为 metadata keys。
- 与 runbook 阈值保持一致，避免多套口径。

### 27.6 热路径健康评分映射（L1）

| 监控信号 | DolphinDB 来源 | 数据地图字段 | 目标 (Gold) | 备注 |
| --- | --- | --- | --- | --- |
| E2E P99 | 流表/订阅延迟 | `hot_e2e_latency_p99_ms` | <= 5000 | event_time -> publish |
| publish_delay P99 | minute_base/minute_rt | `minute_publish_delay_p99_ms` | <= 5000 | minute_end -> publish |
| patch backlog | minute_patch | `patch_backlog_rows` | <= 100000 | 与 runbook 阈值一致 |
| watermark lag | 流引擎水位 | `watermark_lag_ms` | <= 2000 | 仅短期缓冲 |
| quality.pass | 自定义检查 | `quality_pass` | true | 失败时强制 red |
| lineage coverage | 外部血缘 | `lineage_coverage_pct` | >= 0.95 | gold 默认 |

Notes:

- `health_score` 与 `health_status` 由 runbook 规则计算。
- 健康字段写入 data map 快照，不写入策略元数据键。

---


## 28. 测试与验证矩阵

### 28.1 数据质量测试

- schema 一致性与类型校验
- 时序连续性与空值规则
- 主键与维表对齐检查

### 28.2 性能测试

- 批量导入压测
- 高频查询压测
- 流计算吞吐与延迟

### 28.3 一致性测试

- 批流一致对比
- 历史回放与实时输出对齐
- 订阅回放幂等性验证

---


## 29. 风险登记与缓解策略

### 29.1 技术风险

- 分区策略不合理导致查询退化
- 流批混跑导致资源争用
- 兼容性升级引入语义变化

### 29.2 运营风险

- License 约束导致功能不可用
- 插件/SDK 版本不匹配
- 单点配置变更导致服务波动

### 29.3 缓解策略

- 分区评审与基线压测
- 批流隔离与资源配额
- 升级前兼容性回归与灰度

---


## 30. 迁移与切换策略

### 30.1 双写阶段

- 旧平台与 DolphinDB 双写
- 数据一致性对账

### 30.2 灰度切换

- 先切低风险业务
- 再切核心链路

### 30.3 回滚策略

- 兼容级别约束下回滚
- 数据回放作为修复手段

---
