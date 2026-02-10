# 08 ML And Research Governance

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
