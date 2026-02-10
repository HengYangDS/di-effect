# 12 Ops Tooling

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
