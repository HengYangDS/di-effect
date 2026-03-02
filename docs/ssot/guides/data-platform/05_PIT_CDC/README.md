# Data Platform - PIT and CDC

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)

This section is split into smaller documents.

## Index

- **Index**: [Data Platform Guide](../README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)

---

## Sections

- [Data Platform - PIT and CDC - Foundations](01_FOUNDATIONS.md) - PIT foundations, bootstrap,
  partition, capacity
- [Data Platform - PIT and CDC - Operations and Recovery](02_OPERATIONS_RECOVERY.md) - PIT
  operations, recovery workflow
- [Data Platform - PIT and CDC - CDC Merge and Checkpointing](03_CDC_MERGE_CHECKPOINT.md) - CDC
  merge, checkpoint, watermark
- [Data Platform - PIT and CDC - Query and Failure Handling](04_PIT_QUERY_FAILURES.md) - PIT query
  patterns and CDC failure handling
- [Data Platform - RDBMS CDC to PIT PoC](05_RDBMS_CDC_PIT_POC.md) - RDBMS CDC -> PIT zipper PoC and
  evidence
- [Data Platform - Multi-source PIT PoC](06_MULTI_SOURCE_PIT_POC.md) - Multi-source (RDBMS + CSV) ->
  PIT
  zipper PoC
- [Data Platform - Binlog CDC to PIT PoC](07_BINLOG_CDC_PIT_POC.md) - Binlog CDC -> PIT zipper PoC
  (multi-table)
- [Data Platform - PIT and CDC - PIT for A-Share Fundamentals (Three
  Statements)](08_FUNDAMENTAL_PIT_A_SHARE.md) - PIT for A-share fundamentals
  (three statements)

---

## Priority Context

PIT + CDC are Stage 1 deliverables in the quant platform roadmap because upstream overwrites must
retain history. See
[Execution Roadmap - Quant Platform (Batch First, PIT
Required)](../00_INTRO/02_OVERVIEW/16_EXECUTION_ROADMAP_QUANT_PLATFORM_BATCH_FIRST_PIT_REQUIRED.md)
for the execution priorities and exit criteria.
