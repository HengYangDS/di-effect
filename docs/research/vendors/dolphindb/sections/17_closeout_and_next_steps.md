# 17 Closeout And Next Steps

## 201. 外部系统集成清单（专项）

目标: 明确 DolphinDB 在量化平台中的外围系统对接边界。

典型集成:

- 消息队列/流: Kafka -> stream table -> 引擎/订阅。
- 对象存储: 冷数据归档、批量导出/导入。
- 研究环境: Python/Java/CPP SDK + JDBC/ODBC。
- 训练系统: AI DataLoader 作为训练数据入口。

集成原则:

- 数据入口必须幂等，输出必须可追溯。
- 外部系统需纳入 `lineage` 与审计事件。

---


## 202. 高并发查询与资源池隔离（专项）

目标: 在多用户与高并发下保证关键链路稳定。

实践建议:

- 研究查询与生产查询分离资源池。
- 热路径查询优先走 Serving 表/物化视图。
- 限制跨大表 join 与无分区裁剪查询。

Notes:

- 并发与配额策略需与数据契约同步。
- 关键查询必须模板化并登记。

---


## 203. 配置基线与参数模板（专项）

目标: 将常见配置固化为可复用模板。

建议维度:

- 流引擎: `windowSize`, `step`, `acceptedDelay`, `watermark`
- 存储: 副本数、压缩策略、冷热分层
- 运行: 资源池隔离、批流任务优先级

Notes:

- 配置需与业务场景绑定，禁止一刀切。
- 参数变更必须走灰度与回归。

---


## 204. DolphinDB 专项避坑清单（专项）

常见问题:

- 分区过细导致元数据压力与查询退化。
- 更新频繁却使用 OLAP 引擎，导致写入效率下降。
- 高并发查询与批任务混跑，拉高 P99。

规避建议:

- 更新型表优先 PKEY/内存表。
- 分区设计先对齐查询模式，再对齐写入。
- 关键链路独立资源池。

---


## 205. 结论与收口（DolphinDB 适配）

结论要点:

- DolphinDB 在批流一体、时序/OLAP 与高吞吐场景具备显著优势。
- 量化数据平台落地的关键在于分区策略、流批一致与治理闭环。
- 通过平台治理文档的 115-196 章节可形成全量运营体系。

下一步:

- 以最小集数据与 POC 证据包验证 SLA/一致性。
- 固化分区/引擎模板，进入生产灰度。

---


## 206. 下一步规划（阶段路线）

目标: 把“评估结论”转化为可执行的上线路线与里程碑。

阶段规划（建议）:

| 阶段 | 目标 | 关键产出 | 门槛 |
| --- | --- | --- | --- |
| Phase 0 评估 | 需求与基线清晰 | 数据清单、SLA、License 决策 | 范围冻结 |
| Phase 1 POC | 可用性验证 | POC 证据包、压测报告 | 见第 56 节 |
| Phase 2 Pilot | 小规模生产 | HA/监控/权限到位 | L1/L2 达标 |
| Phase 3 Scale | 规模化运营 | 多租户、成本、Runbook | 治理闭环 |
| Phase 4 Optimize | 价值最大化 | ROI/性能持续优化 | KPI 达标 |

关键依赖:

- 上游数据源质量与可用性保证。
- 资源池/集群容量按计划到位。
- 运行与治理模板按平台治理文档落地。

Notes:

- 每个阶段必须产出可审计证据与回滚路径。
- 若门槛未达标，进入整改闭环再推进下一阶段。

---


## 207. Phase 1 POC 执行清单（收敛版）

目标: 用最小闭环验证 DolphinDB 能力与 SLA/一致性。

执行步骤:

1. 范围冻结: 选 1-2 条关键链路（tick -> minute -> serving）。
2. 数据准备: 确认 `schema.version`、分区键与样本窗口。
3. 管道搭建: ingest -> clean -> aggregate -> publish。
4. 性能压测: 吞吐/P95/P99 基线。
5. 一致性验证: 批流一致、PIT/回放对齐。
6. 可靠性演练: 订阅断链、回补、HA 切换。
7. 证据包归档: 生成可审计产出（见第 56 节）。

验收门槛（最小集）:

- L1 P99 <= 5s，覆盖 95% 交易时段。
- 质量门禁通过，PIT 缺口为 0。
- 回放/恢复演练通过，RTO <= 60s。

---


## 208. Phase 1 POC 证据包模板（精简）

必备产出:

- `sla_metrics.csv`（L1/L2/L3 延迟与吞吐）
- `quality_report.json`（质量门禁与漂移指标）
- `lineage_snapshot.json`（输入/输出/脚本版本）
- `backfill_report.json`（回补窗口与对账结果）
- `ops_drill.md`（HA/回放演练记录）

证据包清单（JSON）:

```json
{
  "run_id": "poc_2026_02_10",
  "window": "2026-02-01/2026-02-10",
  "datasets": ["ds://market/minute_rt", "ds://market/minute_pit"],
  "sla": {"p99_e2e_s": 4.8, "p99_publish_delay_s": 4.6},
  "quality": {"gate_pass": true, "pit_gap_count": 0},
  "reliability": {"availability_pct": 99.9, "rto_s": 55},
  "artifacts": [
    "sla_metrics.csv",
    "quality_report.json",
    "lineage_snapshot.json",
    "backfill_report.json",
    "ops_drill.md"
  ]
}
```

Notes:

- 证据包字段与第 56 节保持一致，便于对照。
- 所有产出需绑定 `schema.version` 与 `run_id`。

---
