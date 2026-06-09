---
Status: stable
Date: 2026-04-14
---

# IR Execution Fragment Ledger

- **Status**: Archived
- **Last Updated**: 2026-06-09
- **Reference map**:
  [IR Execution Plan (Pipeline + Query IR + Audit Envelope)](ir-001-execution-plan.md)

## Purpose

Preserve small historical IR execution planning fragments after their standalone files were
compressed out of the archive tree. This ledger is historical evidence only. Current IR, data
platform, and execution authority lives in active OpenSpec specs, accepted decisions, and guide
surfaces.

## Cross-Agent Coordination

Evidence locations:

- `var/evidence/2026-02-26_ir_stage_foundation_pipeline_ir/` (pipeline IR and hashes)
- `var/evidence/2026-02-26_ir_stage_foundation_query_ir_logical/` (Substrait logical IR artifacts)

Pause and resume rules:

- Pause if audit envelope fields are missing in any run.
- Resume when envelope checks pass and hashes are stable across runs.

Rollback rules:

- Roll back to the prior release if IR emission causes regressions.
- Preserve CAS artifacts for audit even on rollback.

## Data Platform Scenario Mapping

The SQL-first extraction and loading flow remains the historical canonical path for MySQL to
DolphinDB. IR emission attaches to compile/export, and Query IR covers the SQL steps that map into
DolphinDB SQL during adapter translation. Unified service layers consume DolphinDB outputs while
audit envelopes tie results to IR hashes for governance.

References:

- [SQL-first extraction and loading][ref-1]
- [DolphinDB in-database transform][ref-2]
- [IR Execution Architecture][ref-3]

[ref-1]: ../../../guides/data-platform/connectors/sql-and-dolphindb.md#sql-first-extraction-and-loading
[ref-2]: ../../../guides/data-platform/connectors/sql-and-dolphindb.md#dolphindb-in-database-transform
[ref-3]: ../../../guides/data-platform/ir-execution-architecture.md
