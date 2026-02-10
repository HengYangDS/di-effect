# 01 Data Products And Examples

## 115. L1 热路径数据产品样例（tick/snapshot/minute）

| dataset_id | tier | freshness_sla_s | publish_sla_s | retention | partition | notes |
| --- | --- | --- | --- | --- | --- | --- |
| ds://market/tick_rt | Gold | 5 | 5 | hot 30d + archive | date+sym | e2e P99 <= 5s |
| ds://market/snapshot_rt | Gold | 5 | 5 | hot 30d + archive | date+sym | book depth 可裁剪 |
| ds://market/minute_rt | Gold | 5 | 5 | hot 180d + archive | date+sym | patch 窗口 10-30m |

Notes:

- `publish_sla_s` 以 `event_time` 到对外可用为准。
- 超出热存的历史数据进入对象存储，仅保 PIT 可追溯。

---


## 116. 端到端样例：tick -> minute -> factor -> memmap

- Ingest: MDL/回传行情进入 `st_tick_raw`，落 `event_time/ingest_time`，执行去重与水位控制。
- Normalize: 写入 `tick_norm`（时序存储），补齐统一标识与 `valid_from/valid_to`。
- Aggregate: 时序引擎生成 `minute_base`，记录 `watermark_lag_s`。
- Patch: `minute_patch` 回补延迟 tick，`patch_backlog_rows` 控制在阈值内。
- Quality: 行数/空值/唯一性校验，`quality.pass=false` 直接阻断发布。
- Publish: 订阅/API 推送，写入 data map 健康快照。
- Export: `minute_base` 定期导出 parquet/arrow 或 `numpy.memmap` 供研究引擎消费。

Notes:

- `memmap` 导出以 `schema.name/version` 为索引，避免研究侧字段漂移。
- 回补完成后必须触发 PIT 一致性校验。

---


## 117. 数据地图实体样例（简版 JSON）

```json
{
  "dataset_id": "ds://market/minute_rt",
  "name": "minute_rt",
  "tier": "gold",
  "owner": "data-platform",
  "source": ["mdl", "ftp"],
  "schema": {"name": "minute_rt_v1", "version": "1.0.0"},
  "partition": {"type": "date+sym"},
  "sla": {"freshness_s": 5, "publish_s": 5},
  "lifecycle": {"retention_days": 30, "archive_uri": "oss://cold/market/minute"},
  "lineage": {"inputs": ["ds://market/tick_rt"], "outputs": ["ds://factor/alpha_base"]},
  "health": {"score": 95, "status": "green", "e2e_latency_ms_p99": 3800}
}
```

Notes:

- `health` 为 data map 扩展字段，不写入策略元数据键。
- `lineage.inputs/outputs` 用于回放与审计追溯。

---


## 118. 消费侧场景映射（建议）

| 消费方 | Tier | 访问方式 | 时效要求 | 备注 |
| --- | --- | --- | --- | --- |
| 研究/分析 | Silver | 批量/API | T+1/T+0 | 支持 as-of 与历史回放 |
| 策略研究 | Gold/Silver | API/订阅 | <= 5s/15s | 分层供给 |
| 实盘交易 | Gold | 订阅/接口 | <= 5s | 只读视图 |
| 风控 | Gold | API | <= 5s | 与实盘共用视图 |
| 报表 | Silver | 批量 | T+1 | 统一口径 |
| 数据服务 | Gold/Silver | API | <= 5s/15s | SLA 受控 |

Notes:

- 同一数据集支持多消费层级时必须显式 tier 与 SLA。
- 报表侧默认走 T+1 口径，避免与 L1 热路径争抢资源。

---


## 119. 批量数据产品样例（基本面/新闻/供应链/研报）

| dataset_id | tier | update_cycle | freshness_sla_s | retention | partition | notes |
| --- | --- | --- | --- | --- | --- | --- |
| ds://fundamental/finance_quarterly | Silver | quarterly | 86400 | hot 5y + archive | report_date+sym | PIT 必须严格 |
| ds://fundamental/valuation_daily | Silver | daily | 43200 | hot 3y + archive | trade_date+sym | 估值口径统一 |
| ds://news/sentiment_daily | Silver | daily | 43200 | hot 2y + archive | trade_date+sym | NLP 版本需固化 |
| ds://supplychain/relationship | Bronze | monthly | 259200 | hot 5y + archive | snapshot_date | 图谱口径需标注 |
| ds://analyst/report_daily | Silver | daily | 43200 | hot 2y + archive | trade_date+sym | 去重与版权合规 |

Notes:

- `update_cycle` 为业务口径，不等价于数据到达频率。
- 批量数据需提供 `as_of_time` 与 `version_tag`，保证回测可复现。

---


## 120. PIT as-of 口径与对账示例（扩展）

原则:

- `event_time` 代表业务发生时刻，`ingest_time` 代表入库时刻。
- PIT 以 `as_of_time` 作为查询锚点，必须使用 `valid_from/valid_to`。

示例查询（伪 SQL）:

```sql
select *
from fundamental.finance_quarterly
where sym = "600000"
  and valid_from <= as_of_time
  and (valid_to > as_of_time or isNull(valid_to));
```

对账建议:

- 关键字段行数对齐 + checksum 对齐。
- `as_of_time` 取交易日收盘后固定时间窗（例如 20:00）。
- 变更回放后需对 PIT 缺口与 diff 分布做复核。

---
