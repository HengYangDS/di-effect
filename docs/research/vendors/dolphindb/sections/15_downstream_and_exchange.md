# 15 Downstream And Exchange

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


## 115. 平台治理与运行模板（已迁移）

- 本文仅保留 DolphinDB 评估相关内容。
- 平台治理与运行模板已迁移至 [platform/governance/README.md](../../../platform/governance/README.md)。
- 迁移文档保留原编号（115-192）以便追溯。

---
