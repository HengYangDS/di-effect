# 06 SLA and Supplier Management: Data Map Fields

## 6.6 Data Map Required Fields (Short)

| Field | Required | Meaning | Example |
| --- | --- | --- | --- |
| dataset_id | yes | global identifier | ds://market/minute_rt |
| owner | yes | owner team | team:data |
| tier | yes | gold/silver/bronze | gold |
| schema.name | yes | schema name | minute_rt_v1 |
| schema.version | yes | version | SCHEMA_VERSION |
| partition | yes | partition strategy | date+sym |
| sla.freshness_s | yes | freshness | policy.sla.l1.baseline_s |
| lineage.inputs | no | upstream deps | ds://market/tick_rt |
| lifecycle.retention_days | yes | retention | RETENTION_DAYS |
| health.score | no | health score | computed |

Notes:

- Missing required fields block publish.
- `health.*` fields are computed, not manually set.
- SLA values should align with the baselines in 6.7 unless explicitly overridden.
- Resolve `SCHEMA_VERSION` from the schema registry and `RETENTION_DAYS` from contracts or SSOT retention baselines.
