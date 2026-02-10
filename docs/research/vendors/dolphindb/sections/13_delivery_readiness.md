# 13 Delivery Readiness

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
