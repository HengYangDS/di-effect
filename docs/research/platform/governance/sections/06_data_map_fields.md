# 06 SLA and Supplier Management: Data Map Fields

## 6.6 Data Map Required Fields (Short)

| Field | Required | Meaning | Example |
| --- | --- | --- | --- |
| dataset_id | yes | global identifier | ds://market/minute_rt |
| owner | yes | owner team | team:data |
| tier | yes | gold/silver/bronze | gold |
| schema.name | yes | schema name | minute_rt_v1 |
| schema.version | yes | version | 1.0.0 |
| partition | yes | partition strategy | date+sym |
| sla.freshness_s | yes | freshness | l1_baseline_s |
| lineage.inputs | no | upstream deps | ds://market/tick_rt |
| lifecycle.retention_days | yes | retention | 180 |
| health.score | no | health score | 95 |

Notes:

- Missing required fields block publish.
- `health.*` fields are computed, not manually set.
- SLA values should align with the baselines in 6.7 unless explicitly overridden.
