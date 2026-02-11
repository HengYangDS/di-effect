# 14 Scale and SLA: Scale Assumptions

## 14.2 Scale Assumptions (200 -> 1000 Datasets)

| Dimension | 200 | 1000 | Key action |
| --- | --- | --- | --- |
| Metadata | semi-manual | automated sync | data map automation |
| Partition strategy | per dataset | unified templates | enforce templates |
| Compute concurrency | single pool | multi-pool isolation | L1/L2/L3 separate pools |
| Cost control | manual review | automatic thresholds | budget alerts |

Notes:

- Dataset tiering and owner binding must complete before scale.
- Metadata and lineage must scale together to preserve maintainability.
