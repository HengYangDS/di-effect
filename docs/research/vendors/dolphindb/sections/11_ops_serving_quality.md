# 11 Ops Serving Quality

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
