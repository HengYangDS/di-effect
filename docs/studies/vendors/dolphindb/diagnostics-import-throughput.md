---
Status: stable
Date: 2026-04-14
---

# Advanced Optimizations: Import Throughput

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-16.03 Large-Scale Import and Write Throughput

Goal: preserve linear scaling for bulk import and historical backfill.

Recommendations:

- Pre-create partitions and schemas to avoid runtime DDL.
- Use large batch writes to reduce DFS metadata pressure.
- Run backfills in partition-parallel batch pools.
- Record `run_id` and checksums for traceability.

Notes:

- Run quality checks and partition reconciliation after bulk import.
- Keep backfills isolated from L1 hot paths.