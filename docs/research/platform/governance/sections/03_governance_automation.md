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

## 175. 跨集群/跨地域与数据主权策略（建议）

目标: 满足数据主权与多地域业务的高可用需求。

策略要点:

- 单写多读: 主集群写入，跨地域只读订阅。
- 关键表异步复制，避免双写冲突。
- 区域隔离: 敏感数据不得跨域同步。
- 灾备切换: 只在故障情况下提升只读到可写。

同步方式（示意）:

| 场景 | 方式 | 备注 |
| --- | --- | --- |
| 低延迟 | 跨集群订阅 | 保持流一致 |
| 历史同步 | 批量导出/导入 | 夜间窗口 |
| 合规隔离 | 脱敏同步 | 视图层输出 |

Notes:

- 数据主权以 `governance.classification` 与 `governance.region` 标签驱动。
- 跨域同步必须记录 `export_event` 与 `replication_log`。

---

## 176. 平台价值度量与 ROI 评估（建议）

目标: 量化平台投入与收益，支撑持续建设。

核心指标:

- 研究效率: 回测周期缩短比例、实验并发数
- 生产稳定性: SLA 达标率、MTTR
- 成本控制: 单数据集成本、存储压缩率
- 业务产出: 新因子上线数量、策略收益贡献

ROI 公式（示意）:

- `roi = (新增收益 - 平台成本) / 平台成本`

评估节奏:

- 月度: SLA/成本/使用度量
- 季度: 研究效率与收益贡献

Notes:

- ROI 评估需绑定 `ownership.team` 与数据产品层级。
- 低 ROI 数据集进入降级/归档评估。

---

## 177. 平台产品化与自助式门户（建议）

目标: 降低接入成本，提高数据消费效率。

门户能力:

- 数据集搜索与分级展示 (gold/silver/bronze)
- 自助申请与审批流程
- SLA/质量/血缘可视化
- 使用度量与成本提示

自助流程（示意）:

1. 检索 `dataset_id` 与查看契约
2. 提交访问申请并选择角色
3. 审批后生成 API/订阅凭证
4. 自助获取示例查询与限流信息

Notes:

- 门户必须与 data map 与权限系统同步。
- 访问与消费行为需进入审计与计费体系。

---

## 178. 数据保留、删除与法律保全（建议）

生命周期状态:

| 状态 | 触发 | 允许操作 | 备注 |
| --- | --- | --- | --- |
| active | 正常生产 | 读写 | 默认 |
| archived | 归档完成 | 只读 | 冷存 |
| legal_hold | 法务保全 | 只读 | 禁止删除 |
| purge_pending | 删除审批通过 | 只读 | 等待执行 |
| purged | 删除完成 | 禁止访问 | 仅留审计 |

删除流程:

1. 提交删除申请与合规审批。
2. 校验 legal_hold 标记与依赖关系。
3. 执行删除并生成 `purge_report.json`。
4. 更新 data map 与审计事件。

Notes:

- 法务保全优先级最高，禁止绕过。
- 删除必须在低峰窗口执行并有回滚方案。

---

## 179. 数据泄露与合规事件响应（建议）

处置流程:

1. 发现: 异常访问/导出/共享告警。
2. 止血: 立即撤销权限与冻结出口。
3. 评估: 影响范围、数据级别、波及租户。
4. 通报: 合规/法务/业务负责人。
5. 复盘: 根因分析与整改计划。

必备证据:

- `access_log.csv`
- `export_event.json`
- `incident_timeline.md`

Notes:

- 高敏数据必须在 24 小时内完成初步通报。
- 所有处置动作需记录 `incident_id`。

---

## 180. 发布冻结与变更窗口（建议）

变更窗口:

| 窗口 | 说明 | 允许变更 |
| --- | --- | --- |
| 交易前 | 开盘前 30m | 仅紧急修复 |
| 交易中 | 交易时段 | 禁止生产变更 |
| 交易后 | 收盘后 30m | 常规发布 |
| 周末 | 非交易日 | 大版本升级 |

紧急变更:

- 需明确 `incident_id` 与回滚窗口。
- 仅允许 L1 热路径必要修复。

---

## 181. 关键链路依赖清单与演练（建议）

依赖清单字段:

| 字段 | 说明 |
| --- | --- |
| dataset_id | 关键数据集 |
| upstream | 上游依赖 |
| downstream | 关键消费方 |
| tier | gold/silver/bronze |
| rto/rpo | 恢复目标 |

演练建议:

- 每季度进行关键链路断流演练。
- 演练结果进入 runbook 与审计。

Notes:

- 关键链路默认按 gold 数据集定义。
- 依赖变化必须同步 data map lineage。

---

## 182. 数据合同测试套件与 CI 门禁（建议）

目标: 在发布前验证契约、质量与兼容性，避免上线后破坏下游。

测试范围:

| 类型 | 内容 | 产出 |
| --- | --- | --- |
| schema | 字段变更/兼容性 | `schema_diff.json` |
| quality | 行数/空值/唯一性 | `quality_report.json` |
| sla | 新鲜度/延迟 | `sla_metrics.csv` |
| contract | API/字段契约 | `contract_check.md` |

门禁规则:

- `schema.version` 变更必须通过兼容性校验。
- Gold 数据集质量门禁失败直接阻断发布。
- SLA 证据包需覆盖交易高峰窗口。

Notes:

- 测试套件与 runbook 口径保持一致。
- 结果必须写入 data map 版本历史。

---

## 183. 数据产品退役与替换流程（建议）

退役流程:

1. 标记 `deprecated=true`，发布公告与替代方案。
2. 进入过渡期，双写/兼容期内保留旧版本。
3. 过渡期结束后冻结写入并关闭对外服务。
4. 归档/删除并更新 data map 与审计事件。

过渡期建议:

| Tier | 过渡期 | 备注 |
| --- | --- | --- |
| Gold | >= 90 天 | 强制对外通知 |
| Silver | >= 60 天 | 可按业务协商 |
| Bronze | >= 30 天 | 内部告知 |

Notes:

- 退役必须附带替代数据集与迁移指南。
- 退役完成后触发成本回收与资源释放。

---

## 184. 访问凭证与密钥生命周期管理（建议）

管理要点:

- 统一由凭证服务签发，绑定 `tenant_id` 与 `role`。
- 默认 90 天轮换，紧急情况下可强制撤销。
- 权限收敛: 最小权限与按需授权。

事件字段（示意）:

| 字段 | 说明 |
| --- | --- |
| credential_id | 凭证编号 |
| subject | 账户/服务 |
| issued_at | 签发时间 |
| expires_at | 过期时间 |
| revoked_at | 撤销时间 |

Notes:

- 所有凭证变更必须进入审计日志。
- 生产环境禁止共享凭证。

---
