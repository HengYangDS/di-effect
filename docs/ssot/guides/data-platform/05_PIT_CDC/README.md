# Data Platform - PIT and CDC

This section is split into smaller documents.

## Index

Index: [../README.md](../README.md)
Back: [../../README.md](../../README.md)

## Sections

- [05_01_FOUNDATIONS.md](05_01_FOUNDATIONS.md) - PIT foundations, bootstrap, partition, capacity
- [05_02_OPERATIONS_RECOVERY.md](05_02_OPERATIONS_RECOVERY.md) - PIT operations, recovery workflow
- [05_03_CDC_MERGE_CHECKPOINT.md](05_03_CDC_MERGE_CHECKPOINT.md) - CDC merge, checkpoint, watermark
- [05_04_PIT_QUERY_FAILURES.md](05_04_PIT_QUERY_FAILURES.md) - PIT query patterns and CDC failure handling
- [05_05_RDBMS_CDC_PIT_POC.md](05_05_RDBMS_CDC_PIT_POC.md) - RDBMS CDC -> PIT zipper PoC and evidence
- [05_06_MULTI_SOURCE_PIT_POC.md](05_06_MULTI_SOURCE_PIT_POC.md) - Multi-source (RDBMS + CSV) -> PIT zipper PoC
- [05_07_BINLOG_CDC_PIT_POC.md](05_07_BINLOG_CDC_PIT_POC.md) - Binlog CDC -> PIT zipper PoC (multi-table)

## Priority Context

PIT + CDC are Stage 1 deliverables in the quant platform roadmap because upstream overwrites
must retain history. See [00_02_OVERVIEW.md](../00_02_OVERVIEW.md#execution-roadmap-quant-platform-batch-first-pit-required)
for the execution priorities and exit criteria.
