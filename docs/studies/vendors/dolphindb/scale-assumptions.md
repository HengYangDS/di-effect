---
Status: stable
Date: 2026-04-14
---

# Scale and SLA: Scale Assumptions

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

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