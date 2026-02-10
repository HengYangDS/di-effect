# 01 Overview And Fit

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
