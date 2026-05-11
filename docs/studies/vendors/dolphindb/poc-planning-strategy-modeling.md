---
Status: stable
Date: 2026-04-14
---

# POC and Strategy: Full-Potential Strategy (Modeling)

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-02.05 Data Modeling and Partitioning

- Base fact tables use time + symbol composite partitions for pruning.
- High-frequency tick/order flows in TSDB; low-frequency wide tables in OLAP.
- Dimension and mutable state use PKEY with CDC under the relevant scope.
- Normalize time fields to avoid multi-timezone ambiguity.
