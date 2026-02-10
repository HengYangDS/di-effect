# DolphinDB 最新官方文档综述与量化平台适配评估（独立研究文档）

- 状态: Draft
- 更新日期: 2026-02-10
- 范围: 基于 DolphinDB 官方文档与发布说明的最新版本梳理（Server 3.00.4）
- 说明: 本文为独立研究文档，不纳入当前框架 SSOT 主文档体系
- 规范性措辞: 仅用于研究建议，落地以 SSOT 为准
- SSOT 参考:
  - [03_SQL_DOLPHINDB.md](../../../ssot/guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB.md)
  - [09_RDBMS_DOLPHINDB_POC.md](../../../ssot/guides/data-platform/04_CONNECTORS/09_RDBMS_DOLPHINDB_POC.md)
  - [11_QUANT_DAILY_E2E.md](../../../ssot/guides/data-platform/04_CONNECTORS/11_QUANT_DAILY_E2E.md)
  - [06_GOVERNANCE_OBSERVABILITY.md](../../../ssot/guides/data-platform/06_GOVERNANCE_OBSERVABILITY.md)
  - [07_HOT_PATH_SLA_RUNBOOK.md](../../../ssot/guides/data-platform/07_OPERATIONS/07_HOT_PATH_SLA_RUNBOOK.md)

---

## 结构说明
- 本文已按主题拆分为多卷，保留原始编号以便交叉引用。
- 平台治理与运行模板见 [platform/governance/README.md](../../platform/governance/README.md)。

| 分卷 | 主题 |
| --- | --- |
| 01-04 | 版本基线、能力、架构与治理评估 |
| 05-06 | 实施蓝图与模板库 |
| 07-08 | 运维、交付与规模化 |
| 09 | 专项优化与收口 |
| 90 | References |

```{toctree}
:caption: 章节
:maxdepth: 1

sections/01_overview_and_fit
sections/02_poc_and_strategy
sections/03_architecture_and_models
sections/04_governance_quality
sections/05_implementation_blueprints
sections/06_templates_and_samples
sections/07_operations_runbooks
sections/08_delivery_and_scale
sections/09_advanced_and_closure
sections/90_references
```
