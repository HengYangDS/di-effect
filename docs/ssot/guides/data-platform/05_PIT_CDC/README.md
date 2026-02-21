# Data Platform - PIT and CDC

- **Status**: Active
- **Last Updated**: 2026-02-08
- **Reference map**: [../00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

This section is split into smaller documents.

## Index

- **Index**: [../README.md](../README.md)
- **Back**: [../../README.md](../../README.md)
- **Spec/Plan/Runner**: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)

______________________________________________________________________

## Sections

- [01_FOUNDATIONS.md](01_FOUNDATIONS.md) - PIT foundations, bootstrap, partition, capacity
- [02_OPERATIONS_RECOVERY.md](02_OPERATIONS_RECOVERY.md) - PIT operations, recovery workflow
- [03_CDC_MERGE_CHECKPOINT.md](03_CDC_MERGE_CHECKPOINT.md) - CDC merge, checkpoint, watermark
- [04_PIT_QUERY_FAILURES.md](04_PIT_QUERY_FAILURES.md) - PIT query patterns and CDC failure handling
- [05_RDBMS_CDC_PIT_POC.md](05_RDBMS_CDC_PIT_POC.md) - RDBMS CDC -> PIT zipper PoC and evidence
- [06_MULTI_SOURCE_PIT_POC.md](06_MULTI_SOURCE_PIT_POC.md) - Multi-source (RDBMS + CSV) -> PIT zipper PoC
- [07_BINLOG_CDC_PIT_POC.md](07_BINLOG_CDC_PIT_POC.md) - Binlog CDC -> PIT zipper PoC (multi-table)
- [08_FUNDAMENTAL_PIT_A_SHARE.md](08_FUNDAMENTAL_PIT_A_SHARE.md) - PIT for A-share fundamentals (three statements)

______________________________________________________________________

## Priority Context

PIT + CDC are Stage 1 deliverables in the quant platform roadmap because upstream overwrites
must retain history. See [00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md#execution-roadmap---quant-platform-batch-first-pit-required)
for the execution priorities and exit criteria.
