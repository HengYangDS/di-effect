# 03 Architecture And Models

## 12. 参考架构与数据流（量化平台标准化落地）

### 12.1 数据分区与数据域

- Raw Zone: 原始行情/成交/订单流，保持最小变换
- Clean Zone: 标准化字段、时区/粒度统一
- Feature Zone: 因子与特征表（批流一致）
- Serving Zone: 策略、风控、回测与分析服务

### 12.2 实时链路（低延迟）

- 市场数据 -> 流表 -> 流计算引擎 -> 实时因子/信号流表
- 实时 join -> 维表/基准表对齐 -> 输出至订阅端
- 关键流表启用 Raft 高可用，确保连续服务

### 12.3 批处理链路（回测与研究）

- 历史表 -> 批作业池 -> 因子回算 -> 特征库
- 通过历史回放对齐实时逻辑，减少双套代码

### 12.4 服务与对外接口

- 研究: Python/Java API 读取与批量计算
- 生产: 订阅式推送与 REST/JDBC 对接下游系统
- 训练: AI DataLoader 对接模型训练与评估

### 12.5 集群拓扑建议

- controller 高可用 + DFS 复制
- data node: 存储与重计算
- compute node: 高并发查询与流计算
- 批作业池隔离长任务，避免冲击实时流

---


## 13. 数据模型模板与分区策略（可复用蓝图）

### 13.1 高频行情主表

- tick: `ts, sym, price, size, side, exch, seq`
- 引擎: TSDB
- 分区: 日期 VALUE/RANGE + sym HASH（COMPO）

### 13.2 K 线与聚合表

- bar: `ts, sym, open, high, low, close, volume, vwap`
- 引擎: TSDB 或 OLAP
- 分区: 日期 VALUE + sym HASH

### 13.3 订单簿与深度快照

- book: `ts, sym, bid_px[], bid_sz[], ask_px[], ask_sz[]`
- 引擎: TSDB
- 分区: 日期 + sym

### 13.4 维表与参考数据

- instrument/ref: `sym, exch, asset_class, tick_size, multiplier`
- 引擎: PKEY 或 OLAP
- 分区: sym HASH

### 13.5 因子与信号

- factor: `ts, sym, factor_*, meta`
- 引擎: OLAP
- 分区: 日期 + sym

### 13.6 持仓与风险

- position: `ts, sym, qty, cost, pnl, risk_*`
- 引擎: PKEY 或 OLAP
- 分区: 日期 + account HASH

---


## 14. 流式计算模式（黄金路径）

### 14.1 实时聚合模式

- 流表 -> time-series/session engine -> bar/指标流表 -> 订阅推送

### 14.2 横截面因子模式

- 流表 -> cross-sectional engine -> 指数/行业因子

### 14.3 实时 join 模式

- 行情流 + 参考表 -> asof/window join -> 标准化因子流

### 14.4 批流一致模式

- 历史回放 -> Reactive State Engine -> 与实时同逻辑输出

### 14.5 CEP 事件模式

- 多类型事件流 -> CEP 规则 -> 事件信号输出

---


## 15. 性能、容量与可靠性策略

### 15.1 性能基线

- 以分区裁剪为第一原则，避免跨分区全量扫描
- 流计算与批作业分离，降低相互干扰
- 高并发分析尽量走 compute node

### 15.2 观测指标建议

- 写入吞吐: rows/s, MB/s
- 查询延迟: P50/P95/P99
- 流延迟: end-to-end lag, backlog
- 资源: CPU, RAM, disk IO, network

### 15.3 可靠性与恢复

- 分区级备份 + 元数据保护
- Raft 复制保障流表连续性
- 历史回放作为应急重算路径

---


## 16. 安全与治理策略

- OAuth SSO 统一认证
- 数据库权限与角色分级
- 批作业与交互查询隔离
- 重要数据变更需审计与审批

---


## 17. 实施路线与里程碑（推荐节奏）

### 17.1 Phase 0: 评估与设计

- 数据规模/类型清单
- 关键查询与延迟目标
- 版本与 License 决策

### 17.2 Phase 1: 基础能力落地

- 集群部署 + 分区策略
- 数据导入与表结构标准化
- 基准查询与性能基线

### 17.3 Phase 2: 批处理与因子回算

- 批作业池与回算流水线
- 因子库与训练数据集

### 17.4 Phase 3: 实时流与批流统一

- 流表 + 引擎 + Streaming SQL
- Reactive State Engine 与历史回放对齐

### 17.5 Phase 4: 治理与生产化

- 监控、备份、权限、SSO
- 容灾与恢复演练

---


## 18. 验收标准与持续优化

### 18.1 验收标准（模板）

- 导入吞吐: 达到目标数据规模的稳定写入
- 查询延迟: 满足核心查询的 P95 目标
- 流延迟: 端到端稳定，符合策略需求
- HA: 单节点故障不影响服务

### 18.2 持续优化

- 查询剖析与分区调整
- 流引擎参数调优
- 批流任务隔离与资源策略迭代

---


## 19. 关键决策矩阵（引擎、分区与计算）

### 19.1 引擎选择矩阵（建议）

| 数据域 | 主要特征 | 推荐引擎 | 关键理由 |
| --- | --- | --- | --- |
| tick/成交/订单流 | 高吞吐、强时序 | TSDB | 时序写入与查询优化 |
| bar/聚合 | 中频、宽表 | TSDB/OLAP | 查询与聚合均衡 |
| 维表/参考数据 | 频繁更新 | PKEY | 实时更新与高效查询 |
| 低延迟状态 | 低延迟、强一致 | IMOLTP | 内存型 OLTP |
| 向量检索 | embedding/检索 | VectorDB | 向量相似度场景 |
| 文本检索 | 事件/舆情 | TextDB | 文本检索与分析 |

### 19.2 分区策略矩阵（建议）

| 表类型 | 分区列 | 建议方案 |
| --- | --- | --- |
| 高维时序主表 | ts + sym | VALUE/RANGE（日期）+ HASH（sym） |
| 聚合表 | date + sym | VALUE（日期）+ HASH（sym） |
| 维表 | sym | HASH（sym） |
| 账户/组合 | date + account | VALUE（日期）+ HASH（account） |

### 19.3 流引擎选择矩阵

| 目标 | 引擎 | 触发方式 |
| --- | --- | --- |
| 固定窗口聚合 | Time-Series Engine | 按固定窗口 |
| 交易时段窗口 | Daily Time-Series Engine | 按交易时段 |
| 动态会话窗口 | Session Window Engine | 按活动间隔 |
| 最新快照因子 | Cross-Sectional Engine | 最新记录 |
| 批流一致因子 | Reactive State Engine | 复用批逻辑 |
| 异常检测 | Anomaly Detection Engine | 规则/指标 |

### 19.4 计算拓扑策略（建议）

- 高频流计算与批作业隔离，避免相互抢占
- compute node 承担高并发查询与流计算
- data node 以存储与重计算为主
- 资源分配以查询延迟与流延迟为主导指标动态调整

---
