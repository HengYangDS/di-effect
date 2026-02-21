# 14 Scale and SLA: Scale Assumptions

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-14.02 Scale Assumptions (N_LOW to N_HIGH Datasets)

| Dimension           | N_LOW         | N_HIGH               | Key action              |
| ------------------- | ------------- | -------------------- | ----------------------- |
| Metadata            | semi-manual   | automated sync       | data map automation     |
| Partition strategy  | per dataset   | unified templates    | enforce templates       |
| Compute concurrency | single pool   | multi-pool isolation | L1/L2/L3 separate pools |
| Cost control        | manual review | automatic thresholds | budget alerts           |

Notes:

- Resolve N_LOW/N_HIGH from the target portfolio scale plan.
- Dataset tiering and owner binding must complete before scale.
- Metadata and lineage must scale together to preserve maintainability.
