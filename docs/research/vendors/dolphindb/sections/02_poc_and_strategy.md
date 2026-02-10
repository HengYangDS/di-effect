# 02 POC And Strategy

## 8. POC 验证清单

- 数据导入吞吐: tick/bar 多 TB 导入速度与压缩比
- 典型查询: `aj`、窗口聚合、跨表 join
- 实时延迟: 端到端延迟与订阅吞吐
- 混合负载: 研究查询 + 实时流 + 回算并发
- 故障恢复: Raft HA 切换与恢复时间
- Python/Java: API 写入与订阅一致性

### 8.1 5s SLA 关键验证

- 端到端 P99: event_time -> publish <= 5s（tick/snapshot/minute）
- 回压与水位: 流表延迟、watermark 调整对吞吐与延迟的影响
- patch 回补: 延迟数据写入与修正对读侧一致性影响
- 资源隔离: 研究查询与流计算并发下的延迟波动

---


## 9. 学习路线（建议）

1. 架构与概览: About + Distributed Architecture + Multi-Model
2. 部署与配置: Standalone/Cluster + Configuration
3. 数据建模: Partitioning + Database Operations
4. 流处理: Engines + Streaming SQL + CEP
5. 运维治理: Backup/Restore + Monitoring + Batch Job
6. 生态接入: API/Plugins + AI DataLoader

---


## 10. 继续推进建议

- 明确目标版本与 License 范围（尤其是低延迟引擎）
- 制定升级与回滚策略（优雅停机 + 兼容性清单）
- 建立 POC 基准与验收阈值（吞吐/延迟/一致性）
- 确认现有生态接入方式（Kafka/REST/ODBC/对象存储）

---


## 11. 全面发挥 DolphinDB 在量化数据平台中的潜力（系统性方案）

### 11.1 场景分层与引擎匹配

- 行情/成交时序: TSDB + 复合分区（日期 + 标的）
- 统计与横截面因子: OLAP + Cross-Sectional Engine
- 实时因子与信号: Reactive State Engine + Streaming SQL
- 事件驱动策略: CEP + Streaming SQL
- 低延迟 OLTP 类场景: IMOLTP 或 PKEY（视数据规模与更新模式）
- 研究与检索: VectorDB/TextDB（用于向量检索或文本分析）

### 11.2 数据建模与分区策略

- 基础主表按 “时间 + 标的” 组合分区，确保分区裁剪
- 高频 tick/订单流用 TSDB，低频宽表与报表用 OLAP
- 维表与可变状态采用 PKEY（适合实时更新与 CDC 结合）
- 统一时间字段规范，避免多时区/多粒度混用

### 11.3 批流一致的计算路径

- 研发阶段: 以批处理复现因子逻辑
- 生产阶段: 同逻辑迁移到 Reactive State Engine
- 回测一致性: 通过历史回放与流式引擎对齐

### 11.4 实时流处理全链路

- 订阅入库: streaming pub/sub 与流表
- 实时聚合: time-series/session engine
- 实时对齐: asof/window join engines
- 实时输出: 订阅推送至下游策略/风控/监控

### 11.5 分布式资源与拓扑设计

- controller 高可用，DFS 复制控制数据可靠性
- data node 聚合存储 + 计算，compute node 承担高并发分析与流计算
- 结合批作业池隔离长任务，避免挤压实时业务

### 11.6 API 与生态融合策略

- Python/Java 为量化研究与交易系统主入口
- Kafka/MQTT/HTTP 插件打通数据源与订阅输出
- AI DataLoader 衔接因子与训练管线

### 11.7 治理与运维

- 备份恢复按分区执行，结合监控与性能诊断
- SSO/OAuth 统一认证，权限与角色策略前置
- 配置变更与升级遵循兼容级别约束

### 11.8 性能与可靠性策略

- 分区裁剪优先，避免跨分区 scan
- 高并发查询走 compute node，流计算与批作业分离
- 关键流表启用 Raft 高可用

### 11.9 量化平台能力最大化路线

1. 基础能力: 数据导入 + TSDB/OLAP + 基础查询与分区
2. 高级能力: 流计算与批流统一 + Reactive State Engine
3. 生态与治理: 插件/API 融合 + 监控 + 备份 + SSO
4. 深化应用: CEP/VectorDB/TextDB + AI DataLoader

---
