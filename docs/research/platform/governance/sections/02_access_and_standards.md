# 02 Access And Standards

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
