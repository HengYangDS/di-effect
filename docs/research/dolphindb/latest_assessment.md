# DolphinDB 最新官方文档综述与量化平台适配评估（独立研究文档）

- 状态: Draft
- 更新日期: 2026-02-10
- 范围: 基于 DolphinDB 官方文档与发布说明的最新版本梳理（Server 3.00.4）
- 说明: 本文为独立研究文档，不纳入当前框架 SSOT 主文档体系

---

## 0. 执行摘要

- 适配结论: 作为集中式量化数据平台底座适配度高，但 L1 5s SLA 需低延迟引擎授权 + 专用资源 + 严格水位与 patch 控制。
- L1 热路径: 流表 + 时序引擎具备能力，但需验证端到端 P99 延迟与回压行为。
- L2/L3: 批流统一、OLAP/TSDB 与 PIT 处理契合度高，适合规模化因子与回算。
- 治理与生态: ACL/SSO 成熟，lineage/data map/质量仍需外部体系或自建配套。
- 下一步: 以 5s SLA 与混合负载为核心门槛完成 POC，再决定规模化引入节奏。

## 1. 版本基线与资料范围

- 服务端版本: 3.00.4（Release Date: 2025-09-05）
- 兼容级别: Level 2（与 3.00.3 兼容）
- 关键里程碑:
  - CEP 引入: 3.00.0
  - Streaming SQL 引入: 3.00.4
- 资料来源: 官方文档与 Release Notes（详见文末 References）

---

## 2. 核心能力全景

### 2.1 定位与系统特性

- 定位: 实时分析与流处理平台，基于高性能时序数据库
- 能力重点: 高吞吐写入、快速查询、复杂分析、分布式并行计算、低延迟流计算
- 事务一致性: ACID + snapshot isolation
- 高可用: 控制器/数据节点/客户端 HA 方案支持

### 2.2 分布式架构与节点角色

- 架构: shared-nothing + 逻辑 DFS
- DFS 元数据: controller 管理 chunk/副本/版本等元数据
- 节点角色:
  - controller: 元数据与集群管理
  - agent: 本机节点启动/停止
  - data node: 存储 + 计算
  - compute node: 仅计算，不存储

### 2.3 多模型存储引擎

- 引擎与适用场景:
  - OLAP: 大规模分析查询
  - TSDB: 典型时序场景（性能与分析均衡）
  - VectorDB: 海量向量检索
  - PKEY: 实时更新与高效查询
  - IMOLTP: 高并发低延迟 OLTP（内存容量约束）
  - TextDB: 文本分析与日志检索

### 2.4 分区策略

- 分区类型: RANGE, HASH, VALUE, LIST
- 组合分区: COMPO（2-3 维组合）
- 关键收益: 查询裁剪、维护简化、并行计算

### 2.5 查询与编程接口

- 脚本语言: DolphinScript（含 SQL-92 兼容语句）
- Python: 支持作为查询层的一部分
- 计算层: 通用算子 + 查询优化 + 向量化执行

### 2.6 数据导入与治理

- 内建导入: `loadText`, `ploadText`, `loadTextEx` 等
- 备份恢复: 以分区为单位，支持文件拷贝与 SQL 序列化
- 监控运维: 性能监控开关、批作业隔离、优雅停机

### 2.7 客户端与生态

- 客户端: VS Code Extension（推荐）、GUI、Web
- API/Connector: Python/Java/C++/C#/R/JavaScript、JDBC、REST/Web API、ODBC
- 插件覆盖: Kafka/MQTT/ZeroMQ、AWS/HDFS/MySQL/ODBC/Kdb+、Arrow/Parquet/HDF5 等
- AI DataLoader: 面向量化因子与模型训练的数据加载

---

## 3. 流处理与批流一致

### 3.1 流计算引擎

- Time-Series Engine: 固定窗口时序聚合
- Daily Time-Series Engine: 交易时段支持
- Session Window Engine: 动态会话窗口
- Cross-Sectional Engine: 分组取最新快照并计算
- Reactive State Engine: 同一逻辑支持批流一致
- Anomaly Detection Engine: 规则与指标异常检测

### 3.2 流式 Join 引擎

- Asof / Window / Equi / Lookup / Left-Semi Join Engines
- 批处理 SQL 亦支持 `aj` (asof join) 与 window join

### 3.3 Streaming SQL

- 持续查询、增量计算、订阅式推送
- 支持复杂 SQL（SELECT/WHERE/JOIN/ORDER BY 等）

### 3.4 CEP 与批流统一

- CEP: 事件模式匹配，面向多类型事件流
- 批流一致: 历史回放 + 统一批流框架，减少双套逻辑

### 3.5 流高可用

- Pub/Sub/Broker 架构 + Raft 复制
- 多副本容错，服务不中断

---

## 4. 最新 Release Notes（Server 3.00.4 重点）

### 4.1 新特性

- MCP Server 支持（含 Dify 连接与集群部署）
- SSO 支持 HTTP，新增配置 `oauthAllowPasswordLoginNodes`
- 低延迟引擎增加 License 控制
- 新增 `attributeTypes`、`histogram` 等函数
- 金融定价与曲线构建相关函数扩展（FICC）

### 4.2 改进

- `subscribeTable` 线程分配优化
- `createCrossSectionalEngine` 支持 columnar tuples
- Orca stream table 权限与跨集群订阅增强
- 分区裁剪与 TIMESTAMP 分区查询优化

### 4.3 修复

- Reactive State Engine 低延迟写入崩溃
- TSDB `sortKey` 为 SYMBOL 时崩溃
- Streaming SQL camelCase 解析错误
- WebSocket 订阅空结果仍推送问题

### 4.4 最近版本里程碑（3.00.0-3.00.3 摘要）

- 3.00.3: 配置访问控制参数、`histogram`、`attributeTypes`
- 3.00.2: 原始脚本日志与控制参数、`gmd5/rowGmd5`
- 3.00.1: `getDBAccess/getTableAccess`、`hmac`、窗口函数增强
- 3.00.0: 数据迁移设置备份/恢复、风险度量函数等

---

## 5. SDK / 插件更新摘要

### 5.1 Python API 3.0.4

- `SimpleDBConnectionPool` 连接池
- Orca 流表写入支持（TableAppender/MTW 等）
- 重连机制与日志优化

### 5.2 Java API 3.00.4

- `StreamingSQLClient` 支持
- MTW 写 Orca 流表
- 向量创建与基础类型写入增强

### 5.3 Plugins 3.00.0

- Kafka: SSL 认证支持
- AWS S3: 私有端点连接
- httpClient: `httpPut`/`httpDelete`
- kdb+: 嵌套列表与压缩格式支持

---

## 6. 兼容性与升级风险（Server 3.00.4）

### 6.1 SQL 与语义变更

- GROUP BY 别名必须在 GROUP BY 中定义
- 矩阵转表列名从固定 `col` 改为变量名前缀
- `toJson` 矩阵 name 字段行为调整

### 6.2 类型与函数行为变化

- `string/symbol/blob` 对 table/tuple/dict 返回同形态
- `string` 不再支持 array vector
- `all/any` 行列计算语义调整
- `iif` 需 true/false 同类型
- DECIMAL 矩阵相关函数返回矩阵

### 6.3 Orca/Streaming 行为变更

- Orca APIs 移除 `capacity:size` 参数
- `dropStreamGraph` 默认不删除流表，需 `includeTables=true`
- HA stream table 禁止 `undef`

### 6.4 其他兼容性调整

- `unifiedExpr` 参数上限 1024
- `objectComponent` 返回字段改为 left/operator/right
- `loadText` 布尔空值解析为 null
- `enlist/flatten` 字典行为变更

---

## 7. Quant Data Platform 适配评估

### 7.1 适配优势

- 时序存储与查询: TSDB + 分区裁剪 + asof/window join
- 实时计算: 多流引擎与 Streaming SQL/CEP
- 批流一致: 历史回放 + Reactive State Engine
- 多模型扩展: VectorDB/TextDB/IMOLTP 覆盖多场景

### 7.2 风险与约束

- 低延迟引擎需 License
- 3.00.4 兼容性变更需回归
- 插件/SDK 需二进制升级
- 生态相对封闭，需评估与现有平台衔接成本

### 7.3 结论（简要）

- 时序分析与实时计算适配度高
- 跨生态/云原生治理能力需验证

### 7.4 与集中式量化平台分层映射

| 层 | 关键引擎/能力 | 适配度 | 备注 |
| --- | --- | --- | --- |
| L1 (<=5s) | Streaming engines + stream tables + TSDB | 有条件 | 需低延迟引擎授权，专用计算与水位控制 |
| L2 (1-5 min) | Streaming SQL + join engines + OLAP | 高 | 适合新闻/分析师等增量补齐 |
| L3 (T+0/T+1) | OLAP/TSDB + 批作业 | 高 | PIT 对齐与归档相对友好 |

---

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

## 20. 数据生命周期与存储分层

### 20.1 分层策略

  - 热数据 (Hot): L1/L2 近期窗口，追求低延迟，驻留在 TSDB/OLAP
  - 温数据 (Warm): L2/L3 中期历史，用于研究与回测，维持可查询
  - 冷数据 (Cold): L3 长期归档，对象存储保留审计与回放

### 20.2 归档与保留

- 原始数据保留周期独立于特征/因子数据
- 支持按分区级别备份/迁移，避免整库迁移
- 冷数据可通过外部对象存储与插件导出/导入流程管理
- 归档策略由 `lifecycle.retention_days` 与 `lifecycle.archive_uri` 控制
- 归档前需完成 PIT 归档一致性检查

---

## 21. 数据一致性与质量策略

### 21.1 数据契约

- 字段规范与时间字段标准化
- 类型与空值规则明确化
- 维表与事实表主键一致性约束

### 21.2 去重与纠错

- 原始数据保持不可变
- 清洗区支持纠错与重算
- 流表与回放通路需保证幂等性

### 21.3 元数据与可追溯

- 统一的元数据登记与版本管理
- 回测与生产结果可追溯到原始分区与输入脚本

---

## 22. 性能与容量规划

### 22.1 容量规划原则

- 以增长曲线估算 12-24 个月数据量
- 分区设计优先保证查询裁剪能力
- 流计算与批查询的峰值资源独立评估

### 22.2 性能基准计划

- 写入基准: rows/s, MB/s
- 查询基准: P50/P95/P99
- 流延迟: end-to-end lag + backlog
- 并发基准: 并发查询 + 流计算 + 回算混合负载

---

## 23. 可靠性、运维与恢复演练

### 23.1 可靠性机制

- Raft 高可用用于关键流表
- controller/data node 级别冗余
- 分区备份与元数据保护

### 23.2 恢复演练

- 定期执行分区级恢复演练
- 重放能力作为应急恢复路径
- 升级回滚遵循兼容级别约束

---

## 24. 安全与权限治理

- OAuth SSO 统一认证入口
- 角色分层与最小权限原则
- 批作业与交互查询分离，避免权限穿透
- 安全策略与审计日志联动

---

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

## 31. 反模式与使用禁区

- 未分区的超大表直接查询
- 流计算与批回算共用同一资源池
- 实时链路缺失幂等机制
- 关键流表未启用 HA

---

## 32. 成本与容量模型（简化版）

### 32.1 成本拆分

- 存储: 原始 + 清洗 + 特征
- 计算: 批处理 + 流计算 + 查询
- 复制: DFS 副本成本

### 32.2 容量估算方式

- 以日增量 * 保留周期估算存储
- 以峰值 QPS 和流吞吐估算计算资源

---

## 33. 组织与治理分工（RACI 视角）

- 数据团队: 数据建模与质量标准
- 平台团队: 集群运维与性能优化
- 量化团队: 因子逻辑与策略消费
- 安全团队: 权限策略与审计

### 33.1 责任矩阵（简版）

| 角色 | L1 | L2 | L3 | 备注 |
| --- | --- | --- | --- | --- |
| 平台 | SLA/资源 | 编排/稳定性 | 归档/回放 | 统一运行规范 |
| 数据工程 | 采集/处理 | 补齐/清洗 | PIT/CDC | 数据正确性 |
| 研究/分析 | 验证/反馈 | 质量验收 | 因子验证 | 业务验收 |
| 运维 | 监控/告警 | 监控/告警 | 监控/告警 | 值班保障 |

---

## 34. 作战级落地计划（模板）

### 34.1 里程碑计划（8-12 周）

- W1-W2: 需求收敛 + 数据盘点 + 版本与 License 决策
- W3-W4: 集群与分区策略落地 + 数据导入流水线
- W5-W6: 批处理与因子回算 + 基准性能测量
- W7-W8: 流计算与批流一致 + Streaming SQL/CEP 验证
- W9-W10: 监控/权限/备份 + 容灾演练
- W11-W12: 灰度切换 + 生产验收

### 34.2 每周交付物

- 设计文档与评审记录
- 基线性能测试报告
- 兼容性与升级清单
- PoC 验收表与回归结果

---

## 35. 具体表结构与脚本策略（规范模板）

### 35.1 表结构规范

- ts 为主时间列，命名统一
- sym 为标的代码，统一编码
- 保留原始字段与标准字段并行

### 35.2 脚本与作业规范

- 批处理作业全部在 batch pool
- 流处理逻辑可回放验证
- 任务命名带数据域 + 版本

---

## 36. 基线压测计划（模板）

### 36.1 导入基线

- 单日 tick 数据导入
- 多日分区导入

### 36.2 查询基线

- asof join P95
- 时间窗口聚合 P95

### 36.3 流计算基线

- end-to-end lag
- backlog 处理能力

---

## 37. 灰度与回滚剧本（模板）

### 37.1 灰度策略

- 先切低频数据与非核心策略
- 观察稳定后切核心链路

### 37.2 回滚策略

- 兼容级别允许回滚
- 保留双写时间窗

---

## 38. 关键指标清单（验收用）

- 导入吞吐（rows/s, MB/s）
- 查询延迟（P95/P99）
- 流延迟（end-to-end lag）
- 故障切换时间
- 资源利用率

---

## 39. 后续优化方向

- 复杂因子计算下沉至流引擎
- 使用 VectorDB/TextDB 扩展检索场景
- 优化分区与索引以降低全表扫描

---

## 40. DolphinDB DDL 模板（量化数据平台）

- 说明: `date` 为分区列，写入前需设置 `date = date(ts)`
- 说明: 引擎参数请按场景指定（OLAP/TSDB/PKEY/IMOLTP/VectorDB/TextDB）

### 40.1 Tick 表（TSDB）

```text
// database: dfs://md_tick
// partition: VALUE(date) + HASH(sym)
db = database("dfs://md_tick", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`price`size`side`exch`seq,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, INT, SYMBOL, SYMBOL, LONG]
)

pt = db.createPartitionedTable(schema, "tick", `date`sym)
```

### 40.2 Bar 表（TSDB/OLAP）

```text
// database: dfs://md_bar
db = database("dfs://md_bar", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`open`high`low`close`volume`vwap,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, DOUBLE, DOUBLE, DOUBLE, LONG, DOUBLE]
)

pt = db.createPartitionedTable(schema, "bar", `date`sym)
```

### 40.3 订单簿快照（TSDB）

```text
// database: dfs://md_book
db = database("dfs://md_book", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`bid_px`bid_sz`ask_px`ask_sz,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE[], INT[], DOUBLE[], INT[]]
)

pt = db.createPartitionedTable(schema, "book", `date`sym)
```

### 40.4 维表（PKEY/OLAP）

```text
// database: dfs://ref
// engine: PKEY (if frequent updates)
db = database("dfs://ref", HASH, [100])

schema = table(
  1:0,
  `sym`exch`asset_class`tick_size`multiplier,
  [SYMBOL, SYMBOL, SYMBOL, DOUBLE, DOUBLE]
)

pt = db.createPartitionedTable(schema, "instrument", `sym)
```

### 40.5 因子表（OLAP）

```text
// database: dfs://factor
db = database("dfs://factor", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`factor_1`factor_2`meta,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, DOUBLE, STRING]
)

pt = db.createPartitionedTable(schema, "factor", `date`sym)
```

---

## 41. 批流一致脚本框架（示意）

```text
// 1) 定义因子函数
def factor_calc(t){
  select ts, sym, avg(price) as f1, std(price) as f2 from t group by sym, ts
}

// 2) 批处理回算
historical = loadTable("dfs://md_tick", "tick")
factor_hist = factor_calc(historical)

// 3) 流式处理
dummy = table(1:0, `ts`sym`price`size, [TIMESTAMP, SYMBOL, DOUBLE, INT])
output = streamTable(1:0, `ts`sym`f1`f2, [TIMESTAMP, SYMBOL, DOUBLE, DOUBLE])

engine = createReactiveStateEngine(
  name="factor_engine",
  metrics=<factor_calc>,
  dummyTable=dummy,
  outputTable=output,
  keyColumn=`sym
)
```

---

## 42. 压测脚本框架（示意）

```text
// 写入压测
data = table(
  1000000:0,
  `date`ts`sym`price`size,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, INT]
)
data[`ts] = now() + 1..1000000
data[`date] = date(data[`ts])
data[`sym] = take(`A`B`C`D, 1000000)
data[`price] = rand(10.0, 1000000)
data[`size] = rand(100, 1000000)
pt = loadTable("dfs://md_tick", "tick")
pt.append!(data)

// 查询压测
select avg(price) from pt where sym=`A and ts >= now()-60000
```

---

## 43. 5s SLA 落地清单（集中式非 colo）

### 43.1 数据路径与表策略

- tick/snapshot/minute 分离表，minute_base + minute_patch 追加写，读侧合并视图。
- 统一 event_time/ingest_time，严格窗口与 watermark 控制。
- 低延迟引擎用于 L1 热路径，批流统一用于 L2/L3 补齐。

### 43.2 资源与隔离

- 热路径专用计算与写入通道，避免研究/回算争抢。
- compute node 负责高并发分析，data node 保障写入与存储。
- 关键流表启用 HA，订阅链路容错与快速恢复。

### 43.3 监控与健康快照

- 监控指标: p99 端到端延迟、publish_delay、backlog、watermark lag。
- 数据地图展示最新健康分值与状态，历史时序留在监控系统。
- 质量与补丁回补状态必须可追踪与可审计。

### 43.4 POC 验收门槛

- L1: tick/snapshot/minute 端到端 P99 <= 5s。
- L2: 增量 enrich 5-15 min 内可用，延迟数据可 patch。
- L3: PIT 归档与回放一致性通过抽样对账。

---

## 44. POC 验收模板（可量化指标）

### 44.1 性能与延迟

| 指标 | 目标 | 备注 |
| --- | --- | --- |
| tick/snapshot/minute E2E P99 | <= 5s | event_time -> publish |
| tick/snapshot/minute E2E P95 | <= 2s | 关键交易时段 |
| minute publish_delay P99 | <= 5s | minute_end -> publish |
| patch backlog | <= 100k rows (gold) | 与 L1 阈值一致 |
| watermark lag P99 | <= 2s | 默认水位参考 |

### 44.2 吞吐与混合负载

| 指标 | 目标 | 备注 |
| --- | --- | --- |
| tick 写入吞吐 | 达到目标峰值 | 以业务峰值为基线 |
| snapshot 写入吞吐 | 达到目标峰值 | 同上 |
| 研究查询并发 | 不影响 L1 P99 | 隔离资源验证 |

### 44.3 正确性与治理

| 指标 | 目标 | 备注 |
| --- | --- | --- |
| PIT 对账差异 | <= 0.5% | 抽样窗口 |
| quality.pass | true | 关键质量检查 |
| lineage coverage | >= 0.95 | 金牌数据 |
| 审计事件 | 完整 | 覆盖运行/降级/回补 |

### 44.4 可用性与恢复

| 指标 | 目标 | 备注 |
| --- | --- | --- |
| 可用性 | >= 99.9% | 交易时段 |
| HA 切换 | <= 60s | controller + stream table |
| 回补耗时 | <= 30 min | 典型 1h 窗口 |

### 44.5 交付物清单

- SLA 仪表盘截图 + 原始监控导出。
- patch/backfill 记录与对账报告。
- 数据地图快照（含健康字段）。
- 资源隔离与并发测试报告。

---

## 45. POC 测试场景矩阵

### 45.1 场景覆盖

| 场景 | 数据集 | 负载 | 关键验证 |
| --- | --- | --- | --- |
| L1 热路径 | tick/snapshot/minute | 峰值写入 + 实时聚合 | P99 <= 5s, watermark lag |
| L2 增量补齐 | news/analyst | 1-5 min 频率 | patch 读侧一致性 |
| L3 PIT 归档 | fundamentals/daily | 夜间回算 | PIT 对账差异 |
| 混合负载 | L1 + research | 并发查询 | L1 延迟不抖动 |

### 45.2 故障与降级

- 断流/延迟: upstream 延迟 1-3 分钟，验证 patch 回补和降级策略。
- 节点重启: data node/compute node 重启，验证恢复时间与订阅连续性。
- 资源争用: 批量查询压测，验证 L1 SLA 保护与隔离策略。

---

## 46. 数据源接入映射（现有环境）

| 上游来源 | 推荐接入方式 | DolphinDB 能力 | 备注 |
| --- | --- | --- | --- |
| MySQL 同步 | CDC + 批量导入 | MySQL 插件 / ETL 入库 | 需验证 CDC 延迟与重复幂等 |
| FTP 文件 | 批量导入 | `loadTextEx` | 避免单文件超大；按分区切分 |
| 对象存储 | 批量导入 | S3/OSS 插件 + `loadTextEx` | 适合冷数据回放 |
| API 拉取 | 外部采集 -> 入库 | Python/Java API | 统一 event_time/ingest_time |
| MDL 日内传输 | 流式入库 | stream table + 引擎 | 关注 P99 延迟与回压 |
| colo 回传行情 | 流式入库 | stream table + 订阅 | 需要稳定 backhaul 链路 |
| 本地文件 | 批量导入 | `loadText`/`ploadText` | PoC 阶段快速验证 |

---

## 47. POC 实施节奏（参考）

### 47.1 2-4 周节奏

- 周 1: 集群部署与基线表结构、样本数据导入。
- 周 2: L1 热路径 PoC（tick -> minute_base -> patch -> publish）。
- 周 3: L2/L3 补齐与 PIT 对账，完成回放验证。
- 周 4: 混合负载压测 + HA 演练 + 报告输出。

### 47.2 退出标准

- L1 P99 <= 5s、patch backlog 可控。
- PIT 对账差异满足阈值，回放可重复。
- 资源隔离与故障恢复符合目标。

---

## 48. 扩展 DDL 模板（交易、订单、持仓）

### 48.1 成交表（TSDB）

```text
// database: dfs://trade
db = database("dfs://trade", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`trade_id`price`qty`side`venue,
  [DATE, TIMESTAMP, SYMBOL, LONG, DOUBLE, LONG, SYMBOL, SYMBOL]
)

pt = db.createPartitionedTable(schema, "trade", `date`sym)
```

### 48.2 订单流表（TSDB）

```text
// database: dfs://order
db = database("dfs://order", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`order_id`price`qty`side`status`action,
  [DATE, TIMESTAMP, SYMBOL, LONG, DOUBLE, LONG, SYMBOL, SYMBOL, SYMBOL]
)

pt = db.createPartitionedTable(schema, "order", `date`sym)
```

### 48.3 持仓表（PKEY 或 OLAP）

```text
// database: dfs://position
// engine: PKEY (if frequent updates)
db = database("dfs://position", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 50])

schema = table(
  1:0,
  `date`ts`account`sym`qty`avg_cost`pnl,
  [DATE, TIMESTAMP, SYMBOL, SYMBOL, LONG, DOUBLE, DOUBLE]
)

pt = db.createPartitionedTable(schema, "position", `date`account)
```

---

## 49. 流引擎配置样例（按官方语法）

### 49.1 Time-Series Engine（窗口聚合）

```text
dummy = table(1:0, `ts`sym`price, [TIMESTAMP, SYMBOL, DOUBLE])
output = streamTable(1:0, `ts`sym`avg_px, [TIMESTAMP, SYMBOL, DOUBLE])

engine = createTimeSeriesEngine(
  name="bar_1m",
  windowSize=60000,
  step=60000,
  metrics=<avg(price) as avg_px>,
  dummyTable=dummy,
  outputTable=output,
  timeColumn=`ts,
  keyColumn=`sym
)
```

### 49.2 Cross-Sectional Engine（最新快照）

```text
dummy = table(1:0, `ts`sym`price, [TIMESTAMP, SYMBOL, DOUBLE])
output = streamTable(1:0, `ts`index_px, [TIMESTAMP, DOUBLE])

engine = createCrossSectionalEngine(
  name="index_calc",
  metrics=<avg(price) as index_px>,
  dummyTable=dummy,
  outputTable=output,
  keyColumn=`sym
)
```

### 49.3 Asof Join Engine（成交对齐报价）

```text
left = streamTable(1:0, `sym`ts`price`qty, [SYMBOL, TIMESTAMP, DOUBLE, INT])
right = streamTable(1:0, `sym`ts`bid`ask, [SYMBOL, TIMESTAMP, DOUBLE, DOUBLE])
output = streamTable(1:0, `sym`ts`price`bid`ask, [SYMBOL, TIMESTAMP, DOUBLE, DOUBLE, DOUBLE])

engine = createAsofJoinEngine(
  name="trade_quote_aj",
  leftTable=left,
  rightTable=right,
  outputTable=output,
  metrics=<price,bid,ask>,
  matchingColumn=`sym,
  timeColumn=`ts
)
```

---

## 50. Streaming SQL 与 CEP 模板

### 50.1 Streaming SQL

```text
share streamTable(1:0, `ts`sym`price`qty, [TIMESTAMP, SYMBOL, DOUBLE, INT]) as trades

queryId = registerStreamingSQL(
  "trade_avg",
  "select sym, avg(price) as avg_px from trades group by sym"
)
```

### 50.2 CEP（事件模式）

```text
share streamTable(1:0, `ts`etype`sym`price`qty, [TIMESTAMP, SYMBOL, SYMBOL, DOUBLE, INT]) as events
// CEP 规则与引擎配置按官方 CEP 文档设置
```

---

## 51. 数据质量校验模板

```text
// 空值检查
select count(*) as null_ts from tick where isNull(ts)

// 去重校验
select sym, ts, count(*) as c from tick group by sym, ts having c > 1

// 主键一致性
select sym from trade where sym not in (select sym from instrument)
```

### 51.1 质量检查项（模板）

| 检查项 | 说明 | 失败处理 |
| --- | --- | --- |
| schema/version | 字段一致性与版本匹配 | 阻断发布 |
| row_count | 关键表行数波动 | 进入隔离区 |
| null_ratio | 关键字段空值比例 | 告警或阻断 |
| key_uniqueness | 主键/组合键唯一性 | 阻断发布 |
| time_order | 时间序列单调性 | 触发回放 |
| pit_gap | PIT 缺口检查 | 冻结 + 回补 |

Notes:

- Gold 数据集默认严格模式，Silver/Bronze 可降级为告警。
- 检查结果应同步到 data map 健康快照。

---

## 52. 扩展 DDL 模板（资金、公司行动、风险、NAV、信号）

### 52.1 资金流水（PKEY/OLAP）

```text
// database: dfs://cash
// engine: PKEY (if frequent updates)
db = database("dfs://cash", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 50])

schema = table(
  1:0,
  `date`ts`account`currency`amount`type`ref_id`balance,
  [DATE, TIMESTAMP, SYMBOL, SYMBOL, DOUBLE, SYMBOL, STRING, DOUBLE]
)

pt = db.createPartitionedTable(schema, "cash_ledger", `date`account)
```

### 52.2 公司行动（OLAP）

```text
// database: dfs://corp_action
db = database("dfs://corp_action", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 50])

schema = table(
  1:0,
  `date`sym`action_type`ratio`cash_div`ex_date`pay_date,
  [DATE, SYMBOL, SYMBOL, DOUBLE, DOUBLE, DATE, DATE]
)

pt = db.createPartitionedTable(schema, "corp_action", `date`sym)
```

### 52.3 风险指标（OLAP）

```text
// database: dfs://risk
db = database("dfs://risk", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 50])

schema = table(
  1:0,
  `date`ts`portfolio`var`cvar`beta`delta`gamma`vega,
  [DATE, TIMESTAMP, SYMBOL, DOUBLE, DOUBLE, DOUBLE, DOUBLE, DOUBLE, DOUBLE]
)

pt = db.createPartitionedTable(schema, "risk_metrics", `date`portfolio)
```

### 52.4 NAV 与绩效（OLAP）

```text
// database: dfs://nav
db = database("dfs://nav", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 50])

schema = table(
  1:0,
  `date`portfolio`nav`pnl`ret`drawdown,
  [DATE, SYMBOL, DOUBLE, DOUBLE, DOUBLE, DOUBLE]
)

pt = db.createPartitionedTable(schema, "nav", `date`portfolio)
```

### 52.5 策略信号（OLAP/TSDB）

```text
// database: dfs://signal
db = database("dfs://signal", COMPO, [VALUE, HASH], [date(2020.01.01)..date(2030.12.31), 100])

schema = table(
  1:0,
  `date`ts`sym`signal`value`confidence`horizon,
  [DATE, TIMESTAMP, SYMBOL, SYMBOL, DOUBLE, DOUBLE, INT]
)

pt = db.createPartitionedTable(schema, "signal", `date`sym)
```

---

## 53. 端到端流式流水线模板（示意）

```text
// 1) 共享流表
share streamTable(1:0, `ts`sym`price`size, [TIMESTAMP, SYMBOL, DOUBLE, INT]) as tick_stream
bar_out = streamTable(1:0, `ts`sym`avg_px, [TIMESTAMP, SYMBOL, DOUBLE])

// 2) 创建流引擎
engine = createTimeSeriesEngine(
  name="bar_1m",
  windowSize=60000,
  step=60000,
  metrics=<avg(price) as avg_px>,
  dummyTable=tick_stream,
  outputTable=bar_out,
  timeColumn=`ts,
  keyColumn=`sym
)

// 3) 订阅输入流 -> 引擎
// subscribeTable(tableName=`tick_stream, actionName="bar_1m_sub", handler=engine, msgAsTable=true)

// 4) 输出落库
def persist_bar(t){
  loadTable("dfs://md_bar", "bar").append!(t)
}
// subscribeTable(tableName=`bar_out, actionName="bar_persist", handler=persist_bar, msgAsTable=true)
```

---

## 54. 查询模板（高频场景）

```text
// 1) asof join: 成交对齐报价
select * from aj(trade, quote, `ts)

// 2) 滚动窗口聚合
select sym, moving(avg, price, 60) as mavg_60 from tick

// 3) 分区裁剪查询
select * from bar where date>=2025.01.01 and date<=2025.01.31 and sym in `A`B`C
```

---

## 55. 参数化压测模板（示意）

```text
def genTick(n, syms){
  t = table(n:0, `date`ts`sym`price`size, [DATE, TIMESTAMP, SYMBOL, DOUBLE, INT])
  t[`ts] = now() + 1..n
  t[`date] = date(t[`ts])
  t[`sym] = take(syms, n)
  t[`price] = rand(10.0, n)
  t[`size] = rand(100, n)
  return t
}

// 参数
n = 1000000
syms = `A`B`C`D`E`F`G`H`I`J
batch = 200000

pt = loadTable("dfs://md_tick", "tick")

for(i in 0..(n/batch-1)){
  pt.append!(genTick(batch, syms))
}
```

---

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

## 62. 命名规范与元数据标准（建议）

### 62.1 数据集命名

- `{domain}_{zone}_{granularity}`: `md_raw_tick`, `md_clean_bar`, `factor_feature_daily`
- 统一数据域前缀: `md`/`trade`/`risk`/`nav`

### 62.2 字段命名

- 时间字段: `ts`（事件时间）+ `date`（分区列）
- 标的字段: `sym`
- 账户字段: `account`

### 62.3 元数据登记

- owner, schema_version, refresh_sla, quality_level
- 变更必须记录在元数据与审计中

### 62.4 数据集接入最小元数据清单

- `dataset.id`, `catalog.owner`, `catalog.tier`
- `schema.name`, `schema.version`
- `governance.classification`, `ownership.team`
- `obs.freshness_sla_s` (L1/L2)
- `lifecycle.retention_days`, `lifecycle.archive_uri`
- `lineage.emit` 与 `inputs/outputs` (可追溯)

---

## 63. 多租户与资源隔离（建议）

- 研究与生产分离：独立 compute 资源池
- 批作业与实时流隔离：避免 P99 被批量作业拖垮
- 高风险查询需受控：排队或限流
- 逻辑隔离：`tenant_id` + 行级过滤 + 视图层脱敏
- 物理隔离：关键租户单库/单表，避免争抢
- 混合策略：Gold 数据物理隔离，Silver/Bronze 逻辑隔离

Notes:

- 权限与脱敏由 `governance.classification` 触发。
- `ownership.team` 绑定运行责任与审计归属。

---

## 64. 发布与变更管理

- 升级前核对兼容级别与变更列表
- 关键脚本变更必须回归验证
- 版本发布使用灰度流程

### 64.1 生产变更门禁模板

| 关口 | 最小要求 | 审计字段 |
| --- | --- | --- |
| 变更申请 | 影响评估、回放窗口 | `release.version`, `ownership.team` |
| 灰度 | 10% 流量或 1-2 交易日 | `canary.percent`, `canary.window` |
| 门禁 | `quality.pass` 与 SLA 达标 | `obs.freshness_sla_s`, `quality.profile` |
| 回滚 | 触发条件与目标版本 | `rollback.trigger`, `rollback.target` |

Notes:

- 高影响变更需附带 lineage diff 与影响范围。
- 门禁策略与 runbook 保持一致，避免双标。

---

## 65. 数据产品化与服务层

- Feature 表与 Serving 表区分
- 下游访问优先读取 Serving 视图或物化表
- 数据产品需配套质量与 SLA 指标

### 65.1 数据产品发布流程（L1/L2/L3）

- L1 (Hot): 发布 v0 minute_base 与 patch，先保低延迟，健康分值与 SLA 快照必须可见。
- L2 (Warm): 1-5 min 内 enrich 补齐，标记 patch 版本，质量与血缘必须齐备。
- L3 (Cold/PIT): T+0/T+1 归档，确保 PIT 一致性，提供回放窗口与一致性报告。

---

## 66. 研究到生产交付流程（模板）

1. 因子研发: 批处理验证正确性
2. 回放验证: 历史回放与实时一致性对齐
3. 流计算上线: Reactive State Engine
4. 生产监控: SLA + 质量监控

---

## 67. SLI/SLO 模板（量化平台）

- SLI: P99 流延迟、P95 查询延迟、写入吞吐
- SLO: L1 P99 <= 5s, L2 <= 15m, L3 <= 24h
- SLA: 99.9% 可用性与可追溯性

### 67.1 数据集分级与 SLA 矩阵（对齐）

| Tier | 适用场景 | L1 E2E P99 | L2 可用性 | L3 归档 | 备注 |
| --- | --- | --- | --- | --- | --- |
| Gold | 实盘/风控 | <= 5s | <= 5 min | T+0/T+1 | 关键业务 |
| Silver | 研究/挖掘 | <= 15s | <= 30 min | T+1 | 可接受延迟 |
| Bronze | 实验/临时 | <= 60s | <= 2h | T+2 | 低优先级 |

Notes:

- SLA 默认由 `catalog.tier` 驱动，可按数据集单独覆盖。
- 覆盖需记录审计与回滚计划。

---

## 68. 运营 Runbook（高频操作）

### 68.1 日常健康检查

- 订阅延迟是否越界（backlog 是否持续增长）
- 关键表写入是否稳定（吞吐与错误率）
- 关键视图是否可读（延迟与一致性）

### 68.2 订阅异常处理

- 判断是否为上游断流或网络抖动
- 重新建立订阅并从最后 offset 继续
- 对延迟数据统一进入 patch 通路

### 68.3 回补流程

- 回补窗口与数据域确认
- 回放历史数据并重新计算
- 对账验证后发布修复结果

### 68.4 L1 热路径异常与降级清单（简版）

| 触发 | 判断信号 | 降级动作 | 恢复条件 |
| --- | --- | --- | --- |
| E2E P99 > 5s | `e2e_latency_ms` | 丢弃重计算指标，仅保 OHLCV | 3 个窗口恢复 |
| publish_delay > 5s | `publish_delay_ms` | 提高 watermark 或缩短聚合 | backlog 清零 |
| patch backlog 激增 | `patch_backlog_rows` | 批量 patch 回补 | patch 低位 |
| 订阅异常 | `sub_error_rate` | 重启订阅或切换备用 | 订阅恢复 |
| 写入失败 | `write_error_rate` | 切换热备表/节点 | 写入稳定 |

Notes:

- 降级动作需记录审计，明确开始与结束时间。
- 恢复后触发回补与一致性验证。

---

## 69. 数据接入与标准化（模板）

### 69.1 统一事件字段

- `event_time`: 原始事件发生时间
- `ingest_time`: 系统入库时间
- `source_id`: 数据来源标识
- `seq`: 幂等序列

### 69.2 接入模式

- 批量: 文件/对象存储 -> `loadTextEx` -> Raw
- 流式: stream table -> 引擎 -> Clean/Feature
- CDC: 变更流 -> PKEY 当前态 -> OLAP 历史快照

---

## 70. Schema 演进与回归策略

- 增加字段优先，避免破坏兼容
- 重要字段变更需双写与比对
- 变更前后保持同口径视图，平滑迁移
- 版本化 `schema.name`/`schema.version`，默认 backward 兼容
- 非兼容变更必须配套回放窗口与回滚路径
- 回放应使用 PIT/patch 机制，避免重写热表

---

## 71. Serving 与物化视图（建议）

- 高频查询优先走 Serving 表或物化视图
- Serving 表按 query pattern 设计字段与分区
- 定期刷新或增量更新，保证稳定 SLA

---

## 72. 自动化测试与门禁

- POC 进入生产前必须完成 L1/L2/L3 三层验证
- 自动化压测脚本与 SLA 报告必须存档
- 引入质量门禁（不达标不可发布）

### 72.1 发布回归与指标对比

- 发布前对关键查询与流延迟做基线对比
- 发布后 24h 内执行回归并对比指标
- 关键差异必须记录在变更日志中

---

## 73. 人员与能力建设

- 平台团队: 集群运维与性能优化
- 数据团队: 建模与质量治理
- 量化团队: 因子逻辑与策略消费
- 安全团队: 权限与审计

---

## 74. 持续改进闭环

- 每月复盘: SLA/成本/质量
- 分区与索引优化计划
- 新功能评估（CEP、VectorDB、TextDB）

---

## 75. 数据产品契约模板（API/服务层）

### 75.1 数据集契约字段

- `name`: 数据集名称
- `owner`: 负责人
- `schema_version`: 版本
- `refresh_sla`: 刷新频率
- `quality_level`: 质量等级

### 75.2 服务契约模板（示意）

```json
{
  "dataset": "md_clean_tick",
  "owner": "data-platform",
  "schema_version": "v1",
  "refresh_sla": "5s",
  "quality_level": "gold",
  "access": {
    "protocols": ["jdbc", "rest", "stream_sub"],
    "default_view": "md_clean_tick_v"
  }
}
```

### 75.3 数据服务/API 合同模板（简版）

```json
{
  "name": "market_minute_rt",
  "dataset_id": "ds://market/minute_rt",
  "schema_name": "minute_rt_v1",
  "owner": "data-platform",
  "tier": "gold",
  "sla_max_duration_s": 2,
  "freshness_sla_s": 5,
  "rate_limit_qps": 200,
  "fields": ["ts", "sym", "open", "high", "low", "close", "vwap", "volume"],
  "access": {
    "roles": ["role:trading", "role:risk"],
    "mask": []
  }
}
```

Notes:

- API 合同需与 `catalog.*` 与 `schema.*` 对齐。
- 变更必须走门禁与回滚流程（见第 64 节）。

### 75.4 版本化与弃用策略（建议）

- API 与数据集同时版本化，旧版本保留过渡期。
- 重大变更必须提供回滚窗口与替代字段说明。
- 版本变更需同步到 data map 与审计日志。

---

## 76. 数据字典与质量规则（模板）

### 76.1 字段字典模板

| 字段 | 类型 | 说明 | 质量规则 |
| --- | --- | --- | --- |
| ts | TIMESTAMP | 事件时间 | 非空 |
| sym | SYMBOL | 标的代码 | 维表可查 |
| price | DOUBLE | 价格 | >= 0 |
| size | INT | 数量 | > 0 |

### 76.2 质量规则清单（示意）

- ts 非空且递增
- sym 必须存在于 instrument
- price >= 0
- size > 0

---

## 77. 数据视图与物化策略

- 统一 view 作为对外接口
- 高并发查询预先物化
- 物化表按 SLA 刷新或增量更新

---

## 78. 事件溯源与审计

- 记录数据写入事件与变更日志
- 对关键视图变更建立审计流程
- 保留关键算子版本与脚本版本

---

## 79. 研发与生产隔离

- 研究环境独立 compute pool
- 生产环境资源隔离与限流
- 测试/开发数据与生产数据隔离

---

## 80. 服务化接口设计（模板）

### 80.1 JDBC 查询服务

- 只读账号 + 只读视图
- 强制查询超时与并发限制

### 80.2 REST/HTTP 查询服务

- 提供标准查询接口与版本化路径
- 返回标准化 JSON/CSV

### 80.3 流订阅服务

- 订阅按主题区分（tick/bar/factor）
- 推送为增量数据，避免全量重算

---

## 81. 运维脚本模板（示意）

### 81.1 订阅重建

- 停止旧订阅
- 重建订阅并恢复 offset
- 确认 backlog 是否下降

### 81.2 回补演练

- 执行历史回放
- 生成 patch 表
- 对账并发布修复

---

## 82. 数据域字典（示意）

| 数据域 | 表 | 关键字段 | 质量规则 |
| --- | --- | --- | --- |
| md | tick | ts, sym, price | ts 非空, price >=0 |
| trade | trade | ts, sym, qty | qty >0 |
| risk | risk_metrics | date, var | var 非空 |

---

## 83. 自动化回归场景（模板）

- 兼容性升级后执行全量查询对比
- 批流一致性验证
- SLA 回归测试

---

## 84. 接口契约示例（REST/JDBC/Stream）

### 84.1 REST 查询（示意）

```json
{
  "query": "select * from md_clean_tick_v where sym in ['A','B'] and date>=2025.01.01",
  "timeout_ms": 3000,
  "limit": 100000
}
```

### 84.2 JDBC 查询约束

- 只读账号访问只读视图
- 强制超时与最大结果行数

### 84.3 流订阅契约

- topic: `tick`, `bar`, `factor`
- schema: `ts`, `sym`, `payload`
- 增量推送，禁止全量扫描

---

## 85. 监控看板布局（建议）

- Ingest: 写入吞吐、错误率、延迟
- Stream: end-to-end lag、backlog、订阅成功率
- Query: P50/P95/P99、慢查询比例
- Storage: 分区大小、DFS 副本状态
- System: CPU/RAM/disk IO/network

---

## 86. 容量估算公式（简版）

- 存储容量 = 日增量行数 * 行大小 * 保留天数 * 副本数
- 热数据内存 = 热分区数据量 * 访问比例
- 计算资源 = 峰值 QPS * 平均耗时 / 并发目标

---

## 87. 分区与索引调优（经验模板）

- 核心表必须包含 `date` 与 `sym` 分区列
- 哈希桶数与数据节点数成比例
- 若使用 TSDB，可考虑设置合理 `sortKey` 优化查询

---

## 88. 资源治理策略（执行要点）

- L1 热路径固定资源池，实时流与批作业分离
- 研究查询配额与限流，避免挤压热路径
- 存储成本以 dataset tier + retention 驱动，超限必须审批
- 关键回放与补齐保留 10-15% 资源冗余
- 预算控制绑定 `ownership.team` 以便追责

---

## 89. 研发发布机制（模板）

- 研发代码入库并版本化
- 回放验证通过后进入灰度
- 生产切换后保留回滚窗口

---

## 90. 多集群协同（可选）

- 跨集群订阅用于容灾与多地域分发
- 关键数据只保留单一写入源，避免双写冲突

---

## 91. 常见故障排查清单

- 订阅延迟上升: 检查 backlog 与网络
- 查询抖动: 检查分区裁剪与资源争用
- 写入失败: 检查权限与磁盘空间

---

## 92. 生产上线 Checklist（简版）

- 版本与兼容级别确认
- 关键流表启用 HA
- 订阅恢复机制与回放通路验证
- SLA/监控看板就绪
- 回滚路径与应急预案完成

---

## 93. 回滚脚本与应急预案（模板）

- 停止新订阅与新写入
- 切换到旧平台/旧表
- 回放补齐缺口数据

---

## 94. 数据目录与血缘管理（模板）

- 数据目录包含 owner, schema_version, refresh_sla
- 血缘记录输入数据集、关键脚本与输出表

---

## 95. 安全与合规（扩展）

- 数据访问权限分级
- 关键数据加密与审计
- SSO + 审计日志联动

---

## 96. 端到端示例路径（概览）

- tick -> bar -> factor -> signal -> serving
- 订阅与回放一致验证
- 质量与 SLA 监控持续跟踪

---

## 97. 与 di-effect 框架对齐点（建议）

| 关注点 | DolphinDB 实现 | di-effect 对齐字段 |
| --- | --- | --- |
| 数据集标识 | db/table/视图 | `dataset.id`, `schema.name`, `schema.version` |
| L1 SLA | 流表 + 引擎 + 水位 | `obs.freshness_sla_s`, `resource.queue` |
| 延迟修正 | minute_patch | `backfill.late_policy=patch` |
| PIT 历史 | zipper + valid_from/valid_to | `pit.gap.count`, `valid_from/valid_to` |
| 质量门禁 | 自定义检查 | `quality.profile`, `quality.pass` |
| 血缘 | 输入/输出表 | `lineage.emit`, `inputs/outputs` |
| 权限治理 | 角色 + ACL | `governance.classification`, `ownership.team` |
| 数据地图 | catalog + health | `catalog.*` + data map health 扩展 |

Notes:

- 健康字段属于 data map 扩展，不应写入策略元数据键。
- 关键字段以数据集为单位配置，避免平台级“全局硬编码”。

---

## 98. Research -> SSOT 升级清单（建议）

- 形成 POC 证据包（见第 56 节），并满足 SLA/一致性门槛。
- 固化表结构与分区策略，输出 `schema.name/version`。
- 补齐血缘与数据地图字段，确保可追溯与可搜索。
- 形成运行手册与降级路径，确保可运维。
- 将关键结论迁移到 SSOT 文档与运行手册（附证据链接）。

---

## 99. 5s SLA 预算拆解（模板）

| 阶段 | 预算 (P99) | 主要信号 | 备注 |
| --- | --- | --- | --- |
| Ingest/Backhaul | <= 1.5s | `ingest_lag_ms` | 含中心化回传与协议解码 |
| Normalize/Dedupe | <= 0.7s | `normalize_ms` | 仅字段映射与去重 |
| Aggregate/Write | <= 2.0s | `write_ms` | minute_base 写入 |
| Publish | <= 0.8s | `publish_ms` | 发布到订阅端 |
| Total | <= 5.0s | `e2e_latency_ms` | L1 端到端目标 |

Notes:

- 预算需在交易高峰与波动期同时满足。
- `watermark` 调整仅用于缓解短期回压，不应成为常态。

---

## 100. 规模扩展假设（200 -> 1000 数据集）

| 维度 | 200 集 | 1000 集 | 关键动作 |
| --- | --- | --- | --- |
| 元数据管理 | 半自动登记 | 自动化同步 | data map 自动生成 |
| 分区策略 | 按日期+标的 | 统一模板 | 强制模板化 |
| 计算并发 | 单池混跑 | 多池隔离 | L1/L2/L3 独立池 |
| 成本控制 | 人工评估 | 自动阈值 | 预算阈值报警 |

Notes:

- 扩展前需完成数据集分级与 owner 绑定。
- 元数据与血缘必须同步扩展，否则平台可维护性下降。

---

## 101. Go/No-Go 决策门槛（建议）

- L1 P99 <= 5s 且稳定覆盖 95% 交易时段。
- patch backlog 长期低于 gold 阈值（<= 100k rows）。
- PIT 对账差异 <= 0.5%，且回放可重复。
- HA 演练满足 RTO <= 60s，恢复后无数据缺口。
- 运维与安全审计通过，运行手册已固化。

---

## 102. 数据成本优化与冷热分层（扩展）

- 冷热分层按访问频率与 SLA 划分
- 高价值特征留在热层，历史原始数据转冷层
- 定期聚合与降采样降低存储成本

---

## 103. 多市场/多时区处理规范

- 统一事件时间与入库时间
- 存储时保留原时区标识
- 对外服务统一输出标准时区

---

## 104. 灾备与多活策略（概念）

- 单写多读，避免双写冲突
- 关键表在主从或多集群备份
- 演练脚本纳入常规运维

---

## 105. 错误预算与 SLA 治理

- 每月 SLA 达标率与错误预算
- 超预算触发降级或限流
- 用预算驱动性能优化优先级

---

## 106. 自动化运营与平台治理

- 关键任务自动巡检与告警
- 异常回补流程标准化
- 指标与成本统一纳入治理面板

---

## 107. 多资产类别数据模型扩展（建议）

### 107.1 股票与 ETF

- `sym`, `exch`, `lot_size`, `sector`, `board`
- 公司行动表与除复权字段单独管理

### 107.2 期货

- `contract`, `expiry`, `multiplier`, `margin_rate`
- 主力/次主力滚动规则单独维护

### 107.3 期权

- `underlying`, `strike`, `expiry`, `option_type`, `multiplier`
- 波动率面与 Greeks 作为独立风险表

### 107.4 外汇与利率

- `ccy_pair`, `tenor`, `curve_id`
- 曲线与贴现因子表统一管理

### 107.5 债券

- `issuer`, `coupon`, `maturity`, `day_count`
- 估值曲线与现金流表分离

### 107.6 资产类别表结构示例（DDL）

#### 107.6.1 股票（Equity）

```sql
// database: dfs://equity_ref
db = database("dfs://equity_ref", HASH, [100])
schema = table(1:0, `sym`exch`lot_size`sector`board, [SYMBOL, SYMBOL, INT, SYMBOL, SYMBOL])
pt = db.createPartitionedTable(schema, "equity_ref", `sym)
```

#### 107.6.2 期货（Futures）

```sql
// database: dfs://futures_ref
db = database("dfs://futures_ref", HASH, [100])
schema = table(1:0, `contract`underlying`expiry`multiplier`margin_rate, [SYMBOL, SYMBOL, DATE, DOUBLE, DOUBLE])
pt = db.createPartitionedTable(schema, "futures_ref", `contract)
```

#### 107.6.3 期权（Options）

```sql
// database: dfs://options_ref
db = database("dfs://options_ref", HASH, [100])
schema = table(1:0, `option_id`underlying`strike`expiry`option_type`multiplier, [SYMBOL, SYMBOL, DOUBLE, DATE, SYMBOL, DOUBLE])
pt = db.createPartitionedTable(schema, "options_ref", `option_id)
```

#### 107.6.4 外汇（FX）

```sql
// database: dfs://fx_ref
db = database("dfs://fx_ref", HASH, [50])
schema = table(1:0, `ccy_pair`tenor`curve_id, [SYMBOL, SYMBOL, SYMBOL])
pt = db.createPartitionedTable(schema, "fx_ref", `ccy_pair)
```

#### 107.6.5 债券（Bond）

```sql
// database: dfs://bond_ref
db = database("dfs://bond_ref", HASH, [100])
schema = table(1:0, `bond_id`issuer`coupon`maturity`day_count, [SYMBOL, SYMBOL, DOUBLE, DATE, SYMBOL])
pt = db.createPartitionedTable(schema, "bond_ref", `bond_id)
```

---

## 108. TSDB/OLAP 索引与排序策略（建议）

- TSDB: 高频写入 + 时序查询，优先 `sym+ts` 排序（`sortKey`）
- OLAP: 宽表分析 + 批量聚合，避免过度频繁的小写入
- 查询必须包含分区列，确保裁剪
- 避免在高基数字段上做错误排序导致写入退化

---

## 109. 延迟/乱序数据处理（建议）

- 使用 `acceptedDelay` 等窗口参数吸收短期乱序
- 超出窗口的数据进入 patch 通路
- watermark 仅用于短期缓冲，不作为常态策略

---

## 110. 多环境配置与发布策略

- Dev/Staging/Prod 分离
- 配置变更必须回归验证
- 发布前后对关键查询与流延迟做对比

---

## 111. 可视化与下游消费

- Grafana 数据源用于监控与业务看板
- BI 工具通过 JDBC/ODBC 访问只读视图
- 下游系统优先消费 Serving 表

---

## 112. 导出与交换格式

- Parquet/Arrow/HDF5 作为主要交换格式
- 历史归档优先批量导出到对象存储

---

## 113. 模型训练数据构建

- Feature 表统一管理训练集与标签
- AI DataLoader 作为训练数据入口
- 训练与回测使用同源数据

---

## 114. 扩缩与资源策略

- cluster scale out 后进行数据再均衡
- 新增节点优先承接热分区
- 高峰期保持流计算优先级

---

## 115. L1 热路径数据产品样例（tick/snapshot/minute）

| dataset_id | tier | freshness_sla_s | publish_sla_s | retention | partition | notes |
| --- | --- | --- | --- | --- | --- | --- |
| ds://market/tick_rt | Gold | 5 | 5 | hot 30d + archive | date+sym | e2e P99 <= 5s |
| ds://market/snapshot_rt | Gold | 5 | 5 | hot 30d + archive | date+sym | book depth 可裁剪 |
| ds://market/minute_rt | Gold | 5 | 5 | hot 180d + archive | date+sym | patch 窗口 10-30m |

Notes:

- `publish_sla_s` 以 `event_time` 到对外可用为准。
- 超出热存的历史数据进入对象存储，仅保 PIT 可追溯。

---

## 116. 端到端样例：tick -> minute -> factor -> memmap

- Ingest: MDL/回传行情进入 `st_tick_raw`，落 `event_time/ingest_time`，执行去重与水位控制。
- Normalize: 写入 `tick_norm`（TSDB），补齐统一标识与 `valid_from/valid_to`。
- Aggregate: 时序引擎生成 `minute_base`，记录 `watermark_lag_s`。
- Patch: `minute_patch` 回补延迟 tick，`patch_backlog_rows` 控制在阈值内。
- Quality: 行数/空值/唯一性校验，`quality.pass=false` 直接阻断发布。
- Publish: 订阅/API 推送，写入 data map 健康快照。
- Export: `minute_base` 定期导出 parquet/arrow 或 `numpy.memmap` 供研究引擎消费。

Notes:

- `memmap` 导出以 `schema.name/version` 为索引，避免研究侧字段漂移。
- 回补完成后必须触发 PIT 一致性校验。

---

## 117. 数据地图实体样例（简版 JSON）

```json
{
  "dataset_id": "ds://market/minute_rt",
  "name": "minute_rt",
  "tier": "gold",
  "owner": "data-platform",
  "source": ["mdl", "ftp"],
  "schema": {"name": "minute_rt_v1", "version": "1.0.0"},
  "partition": {"type": "date+sym"},
  "sla": {"freshness_s": 5, "publish_s": 5},
  "lifecycle": {"retention_days": 30, "archive_uri": "oss://cold/market/minute"},
  "lineage": {"inputs": ["ds://market/tick_rt"], "outputs": ["ds://factor/alpha_base"]},
  "health": {"score": 95, "status": "green", "e2e_latency_ms_p99": 3800}
}
```

Notes:

- `health` 为 data map 扩展字段，不写入策略元数据键。
- `lineage.inputs/outputs` 用于回放与审计追溯。

---

## 118. 消费侧场景映射（建议）

| 消费方 | Tier | 访问方式 | 时效要求 | 备注 |
| --- | --- | --- | --- | --- |
| 研究/分析 | Silver | 批量/API | T+1/T+0 | 支持 as-of 与历史回放 |
| 策略研究 | Gold/Silver | API/订阅 | <= 5s/15s | 分层供给 |
| 实盘交易 | Gold | 订阅/接口 | <= 5s | 只读视图 |
| 风控 | Gold | API | <= 5s | 与实盘共用视图 |
| 报表 | Silver | 批量 | T+1 | 统一口径 |
| 数据服务 | Gold/Silver | API | <= 5s/15s | SLA 受控 |

Notes:

- 同一数据集支持多消费层级时必须显式 tier 与 SLA。
- 报表侧默认走 T+1 口径，避免与 L1 热路径争抢资源。

---

## 119. 批量数据产品样例（基本面/新闻/供应链/研报）

| dataset_id | tier | update_cycle | freshness_sla_s | retention | partition | notes |
| --- | --- | --- | --- | --- | --- | --- |
| ds://fundamental/finance_quarterly | Silver | quarterly | 86400 | hot 5y + archive | report_date+sym | PIT 必须严格 |
| ds://fundamental/valuation_daily | Silver | daily | 43200 | hot 3y + archive | trade_date+sym | 估值口径统一 |
| ds://news/sentiment_daily | Silver | daily | 43200 | hot 2y + archive | trade_date+sym | NLP 版本需固化 |
| ds://supplychain/relationship | Bronze | monthly | 259200 | hot 5y + archive | snapshot_date | 图谱口径需标注 |
| ds://analyst/report_daily | Silver | daily | 43200 | hot 2y + archive | trade_date+sym | 去重与版权合规 |

Notes:

- `update_cycle` 为业务口径，不等价于数据到达频率。
- 批量数据需提供 `as_of_time` 与 `version_tag`，保证回测可复现。

---

## 120. PIT as-of 口径与对账示例（扩展）

原则:

- `event_time` 代表业务发生时刻，`ingest_time` 代表入库时刻。
- PIT 以 `as_of_time` 作为查询锚点，必须使用 `valid_from/valid_to`。

示例查询（伪 SQL）:

```sql
select *
from fundamental.finance_quarterly
where sym = "600000"
  and valid_from <= as_of_time
  and (valid_to > as_of_time or isNull(valid_to));
```

对账建议:

- 关键字段行数对齐 + checksum 对齐。
- `as_of_time` 取交易日收盘后固定时间窗（例如 20:00）。
- 变更回放后需对 PIT 缺口与 diff 分布做复核。

---

## 121. 字段级权限与脱敏策略模板（示意）

| role | allow_fields | mask_fields | notes |
| --- | --- | --- | --- |
| role:research | * | - | 内部研究全量 |
| role:trading | ts,sym,price,volume | - | 交易只读 |
| role:external | ts,sym,close | close:round_2 | 外部访问 |

示例策略（JSON）:

```json
{
  "dataset_id": "ds://market/minute_rt",
  "rules": [
    {"role": "role:research", "allow": ["*"], "mask": []},
    {"role": "role:external", "allow": ["ts", "sym", "close"], "mask": ["close:round_2"]}
  ]
}
```

Notes:

- 脱敏应在视图层或 API 层实现，避免污染原始表。
- 审计必须记录访问人、时间、字段与策略版本。

---

## 122. 数据接入与入库策略矩阵（扩展）

| 源类型 | 模式 | 目标层 | 幂等键 | 典型延迟 | 回补策略 |
| --- | --- | --- | --- | --- | --- |
| MySQL 同步 | CDC + 批量 | Raw -> ODS | pk + op_ts | 1-10s | 以 op_ts 回放 |
| FTP 文件 | 批量 | Raw -> ODS | file_hash | 5-60m | 重放 + 去重 |
| 对象存储 | 批量 | Raw -> ODS | file_hash | 5-60m | 重放 + 去重 |
| API 拉取 | 拉取/回补 | Raw -> ODS | source_id | 1-30m | 回补窗口 |
| MDL 日内 | 流式 | Raw -> L1 | tick_id | 50ms-2s | patch 机制 |

Notes:

- Raw 层必须保存原始字段与来源标识。
- ODS 仅做规范化与去重，不做复杂计算。

---

## 123. 质量门禁阈值建议（按数据类型）

| 类型 | 关键检查 | 建议阈值 | 失败动作 |
| --- | --- | --- | --- |
| tick/snapshot | 去重率 | <= 0.5% | 阻断发布 |
| tick/snapshot | 时间乱序 | <= 0.1% | 触发回放 |
| minute | 缺口率 | <= 0.2% | patch 回补 |
| 日频 | 行数波动 | <= 2% | 进入隔离区 |
| 基本面 | 关键字段空值 | <= 0.5% | 阻断发布 |
| 新闻 | 去重率 | <= 2% | 降级告警 |

Notes:

- 阈值需按资产类别与交易所特性细分。
- Gold 数据集违反阈值直接阻断，Silver/Bronze 可降级。

---

## 124. 研究与生产一致性校验模板（建议）

步骤:

1. 固定 `schema.name/version` 与 `as_of_time`。
2. 研究环境与生产环境同时跑关键 DAG。
3. 对比 `row_count`、`checksum`、分位数统计。
4. 对 diff 明细做采样复核，记录偏差原因。

建议门槛:

- 行数偏差 <= 0.1%
- checksum 偏差必须为 0
- 关键统计分位偏差 <= 0.5%

---

## 125. 数据资产命名与版本规范（简版）

- `dataset_id`: `ds://{domain}/{name}`，避免环境前缀。
- `schema.name`: `{name}_v{major}`，例如 `minute_rt_v1`。
- `schema.version`: `major.minor.patch`，仅重大变更升 `major`。
- `partition`: 统一 `date+sym` 或 `trade_date+sym`，避免多样化。
- `tier`: 只允许 `gold/silver/bronze` 三类。

Notes:

- 命名与版本是多租户治理的第一道门禁。
- 生产禁止使用 `tmp`、`test`、`dev` 等非规范命名。

---

## 126. Lineage 与治理事件统一格式（简版）

事件类型建议:

- `ingest`, `transform`, `publish`, `backfill`, `schema_change`
- `quality_gate`, `access_grant`, `access_revoke`

事件模板（JSON）:

```json
{
  "event_id": "evt_20260210_001",
  "event_type": "transform",
  "ts": "2026-02-10T12:00:00Z",
  "dataset_id": "ds://market/minute_rt",
  "schema": {"name": "minute_rt_v1", "version": "1.0.0"},
  "producer": "dagster:minute_pipeline",
  "inputs": ["ds://market/tick_rt"],
  "outputs": ["ds://market/minute_rt"],
  "metrics": {"row_count": 1200000, "checksum": "md5:xxxx"},
  "result": "success"
}
```

Notes:

- 事件落地后同步到 data map lineage 与审计日志。
- `schema_change` 必须包含变更原因与回滚窗口。

---

## 127. data map 健康评分计算模板（示意）

L1 核心指标权重:

| 指标 | 权重 | 计算 |
| --- | --- | --- |
| e2e_latency_p99 | 0.35 | 超阈值按比例扣分 |
| freshness_s | 0.25 | 超阈值按比例扣分 |
| patch_backlog_rows | 0.15 | 超阈值按比例扣分 |
| quality_pass | 0.15 | 失败直接扣 30 |
| pit_gap_count | 0.10 | >0 直接扣 20 |

示例公式:

- `score = 100 - sum(weight_i * penalty_i)`
- `status`: `green >= 90`, `yellow >= 75`, `red < 75`

Notes:

- 分数仅用于可视化与分层路由，不替代运行门禁。
- L2/L3 可降低延迟权重，提高质量与成本权重。

---

## 128. L1/L2/L3 运维手册模板（简版）

| Tier | 触发条件 | 处理动作 | 回滚/降级 | 责任 |
| --- | --- | --- | --- | --- |
| L1 | e2e P99 > 5s | 资源隔离 + 水位调整 | 降级到分钟级 | 平台/数据 |
| L1 | patch backlog > 阈值 | 暂停发布 + 回补 | 回滚到上版 | 数据 |
| L2 | 延迟 > 15m | 队列扩容 + 并发限制 | 降级为 T+1 | 平台 |
| L3 | 延迟 > 24h | 失败重跑 | 降级为历史快照 | 数据 |

Notes:

- L1 处理需在 5 分钟内完成初步止血。
- L2/L3 允许人工介入，但必须记录审计。

---

## 129. 回放/降级/回滚演练清单（建议）

| 演练项 | 频率 | 核心目标 | 验收 |
| --- | --- | --- | --- |
| L1 热路径回放 | 月度 | patch 机制稳定 | PIT 缺口为 0 |
| schema 回滚 | 季度 | 回滚窗口可执行 | 10 分钟内恢复 |
| 权限失误回收 | 月度 | 审计与撤销 | 5 分钟内撤销 |
| 冷热分层迁移 | 半年 | 成本可控 | 查询不降级 |

Notes:

- 演练产出必须进入 runbook 记录。
- 回放演练需覆盖交易高峰与低峰。

---

## 130. 订单簿与微观结构数据处理策略（建议）

目标: 在保留 L2/L3 细粒度数据的同时，确保 L1 热路径稳定。

核心策略:

- 原始更新流 `book_update` 追加写入 (append-only)，保证可回放。
- 维护 `book_state` (PKEY/内存表) 保存当前盘口状态，支撑查询与风控。
- 定期快照 `book_snapshot` (每 N 秒/每 M 条更新)，用于快速重建。
- `seq`/`exchange_ts` 保序与乱序校验，晚到进入 patch 通路。
- L1 服务只发布 top-of-book 或 top-N，完整深度只在研究侧开放。

示例字段 (建议):

- `date`, `ts`, `sym`, `side`, `price`, `size`, `level`, `action`, `seq`, `src`

Notes:

- 高频盘口建议分流计算资源，避免影响 minute/factor 热路径。
- `action` 统一定义 (`add`/`update`/`delete`) 以便重放一致。

---

## 131. 多源行情融合与一致性机制（建议）

融合目标: 提升数据可用性与可追溯性，避免单源失真。

关键做法:

- 每条记录保留 `src`, `ingest_time`, `latency_ms`, `quality_rank`。
- 形成 `primary` 与 `secondary` 策略: 交易时段优先主源，非交易时段降级。
- 通过 `best_quote`/`best_trade` 流聚合生成 “黄金源”。
- 若多源分歧超过阈值，触发 `quality.pass=false` 并写入异常报告。

一致性指标:

- 覆盖率 (coverage), 差异率 (divergence), 延迟偏差 (latency_delta)。
- 与 `data map health` 结合，用于路由与降级。

---

## 132. 交易日历与时区对齐策略（建议）

目标: 统一跨市场事件时间、交易日与会话切片。

建议表:

- `calendar`(trade_date, exch, tz, session_start, session_end, is_trading_day)
- `session`(trade_date, session_id, open_ts, close_ts, half_day_flag)

处理原则:

- 写入时统一落 `event_time` 与 `ingest_time`。
- `trade_date` 由 `calendar` 映射，不直接由 `date(event_time)` 推断。
- DST/半日市必须进入 `calendar`，避免 bar 错位。

企业行动:

- 复权因子与行动表独立管理，形成 `adj_factor` 视图。
- 复权处理在研究层/Serving 层显式区分，避免混口径。

---

## 133. 实时风险与限额监控流水线（建议）

目标: 利用 DolphinDB 流引擎完成实时风控与告警。

设计要点:

- `positions` 使用 PKEY/状态表保存当前持仓。
- 行情流与 `positions` 通过 `aj`/流 join 计算实时敞口。
- 关键指标 (VaR, Exposure, Limit) 写入 `risk_rt`。
- 超阈值触发告警并落入 `risk_alert` 表。

最低可用指标:

- `exposure_abs`, `exposure_net`, `var_1d`, `limit_breach_flag`

---

## 134. 特征服务化与在线/离线一致性（建议）

目标: 同一特征逻辑同时支撑研究与在线推理。

建议结构:

- `feature_registry`(feature_id, expr, window, version, owner, ttl)
- `feature_offline`(批处理结果, PIT 可回放)
- `feature_online`(流式实时结果, 低延迟)

一致性原则:

- 复用同一段 UDF/脚本逻辑，避免 “两套实现”。
- 使用 `as_of_time` + `valid_from/valid_to` 对齐历史与实时。
- `feature_version` 与 `schema.version` 绑定，回测可复现。

---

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

- 轻度: 调整 `acceptedDelay`/`watermark`，短期吸收乱序。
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

## 163. 特征仓库与模型监控闭环（建议）

目标: 保障在线/离线特征一致性与模型稳定性。

特征仓库元数据（建议）:

| 字段 | 说明 | 示例 |
| --- | --- | --- |
| feature_id | 特征标识 | feat_vwap_1m |
| expr | 计算表达式 | vwap(price, size) |
| window | 窗口 | 1m |
| owner | 负责人 | team:alpha |
| version | 版本 | 2.1.0 |
| ttl | 在线保留 | 30d |
| inputs | 上游依赖 | ds://market/tick_rt |

监控维度:

- online/offline parity: 线上与离线特征分布差异
- training/serving skew: 训练与线上分布偏差
- label delay: 标签到达延迟与缺口

漂移阈值（示意）:

| 指标 | 阈值 | 动作 |
| --- | --- | --- |
| PSI | > 0.2 | 告警 |
| KS | > 0.1 | 触发回放对比 |
| parity_diff | > 1% | 阻断发布 |

Notes:

- 特征版本与 `schema.version` 绑定，回测可复现。
- 线上特征回填必须记录 `feature_run_id`。

---

## 164. 回测追溯与实验管理（建议）

目标: 让研究结果可复现、可审计、可回滚。

实验元数据:

| 字段 | 说明 | 示例 |
| --- | --- | --- |
| experiment_id | 实验编号 | exp_20260210_001 |
| dataset_version | 数据版本 | minute_rt_v1@1.0.0 |
| feature_version | 特征版本 | feat_set_v3 |
| code_commit | 代码版本 | git:abcd123 |
| as_of_time | 回测锚点 | 2026-02-10 20:00 |
| result_uri | 结果位置 | oss://exp/exp_001 |

回测产出（建议）:

- `metrics.json` (收益/回撤/胜率)
- `positions.parquet`
- `signals.parquet`
- `data_lineage.json`

Notes:

- 实验结果必须绑定 `schema.version` 与 `as_of_time`。
- 高影响策略上线前必须完成复现实验。

---

## 165. 跨市场/跨时区交易日切片与合约滚动（建议）

目标: 统一多市场交易日与期货连续合约口径。

建议表:

- `calendar`(trade_date, exch, tz, session_start, session_end)
- `contract_roll`(underlying, roll_date, front, next, rule)

滚动规则（示意）:

| 资产 | 规则 | 备注 |
| --- | --- | --- |
| IF | 到期前 N 日换月 | N=5 |
| CU | 交易量切换 | 成交量占比 > 60% |
| FX | 无滚动 | 连续报价 |

Notes:

- `roll_date` 与 `trade_date` 统一由 `calendar` 控制。
- 连续合约必须保存原合约字段，保证回测可追溯。

---

## 166. 事件驱动治理编排（建议）

目标: 用事件驱动自动化治理动作，减少人工干预。

事件类型:

- `quality_fail`, `sla_breach`, `schema_change`, `backfill_done`
- `access_grant`, `access_revoke`, `data_export`

规则示例:

| 事件 | 条件 | 动作 |
| --- | --- | --- |
| quality_fail | Gold 数据集 | 阻断发布 + 通知 |
| sla_breach | P0 | 触发降级 + 回放 |
| schema_change | major | 冻结发布 + 回滚 |

动作模板（JSON）:

```json
{
  "event_type": "quality_fail",
  "dataset_id": "ds://market/minute_rt",
  "action": ["block_publish", "notify:oncall", "start_backfill"],
  "runbook_id": "rbk_l1_hotpath_001",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- 规则必须与门禁、runbook、SLA 口径一致。
- 自动化动作需保留审计轨迹与回滚路径。

---

## 167. 租户接入与权限开通流程（建议）

接入流程:

1. 租户登记: `tenant_id`, `cost_center`, `owner`。
2. 数据集申请: 明确 `dataset_id` 与使用场景。
3. 权限审批: 角色范围 + 字段级策略。
4. 访问验证: 样例查询与 SLA 验证。
5. 合规备案: 审计事件落库。

必备材料:

- `access_request.md`（用途、范围、时效）
- `role_matrix.csv`（角色与字段）
- `approval_record.json`（审批链路）

Notes:

- 申请与审批必须可追溯，避免口头授权。
- 超过 90 天未使用的权限自动回收。

---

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

## References

- https://docs.dolphindb.com/en/about_dolphindb.html
- https://docs.dolphindb.com/en/Database/DatabaseandDistributedComputing/DistributedDatabase.html
- https://docs.dolphindb.com/en/Database/Multi-Model%20Database/multi_model_database.html
- https://docs.dolphindb.com/en/Database/data_partitioning.html
- https://docs.dolphindb.com/en/Streaming/time_series_engine.html
- https://docs.dolphindb.com/en/Streaming/join_engines.html
- https://docs.dolphindb.com/en/Streaming/Streaming_SQL.html
- https://docs.dolphindb.com/en/Streaming/ComplexEventProcessing.html
- https://docs.dolphindb.com/en/Streaming/unified_batch_and_stream_processing.html
- https://docs.dolphindb.com/en/Streaming/str_replay.html
- https://docs.dolphindb.com/en/Tutorials/streamingHA.html
- https://docs.dolphindb.com/en/Migration/data_import_method.html
- https://docs.dolphindb.com/en/Maintenance/BackupandRestore.html
- https://docs.dolphindb.com/en/Maintenance/BatchJobManagement.html
- https://docs.dolphindb.com/en/Maintenance/PerformanceMonitoring.html
- https://docs.dolphindb.com/en/Maintenance/single_sign_on.html
- https://docs.dolphindb.com/en/Maintenance/shutdown.html
- https://docs.dolphindb.com/en/API/ai_dataloader.html
- https://docs.dolphindb.com/en/Plugins/chap_plugin.html
- https://docs.dolphindb.com/en/ReleaseNotes/server/server_3_00_4.html
- https://docs.dolphindb.com/en/ReleaseNotes/compatibility/server_3_00_4.html
- https://docs.dolphindb.com/en/ReleaseNotes/compatibility/compatibility_levels.html
- https://docs.dolphindb.com/en/pydoc/ReleaseNotes/3_0_4.html
- https://docs.dolphindb.com/en/javadoc/release/3_00_4.html
- https://docs.dolphindb.com/en/ReleaseNotes/plugins/plugin_3_00_0.html
