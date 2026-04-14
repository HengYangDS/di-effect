---
Status: stable
Date: 2026-04-14
---

# Data Platform Scenario Mapping

- **Status**: Active
- **Last Updated**: 2026-03-31
- **Reference map**: [IR Execution Plan (Pipeline + Query IR + Audit Envelope)](../ir-001-execution-plan.md)

## Data Platform Scenario Mapping (MySQL -> DolphinDB -> Service)

The SQL-first extraction and loading flow remains the canonical path for MySQL to DolphinDB. IR
emission attaches to compile/export, and Query IR covers the SQL steps that map into DolphinDB SQL
during adapter translation. Unified service layers consume DolphinDB outputs while audit envelopes
tie results to IR hashes for governance.

References:

- [`docs/guides/data-platform/connectors/sql-and-dolphindb.md#sql-first-extraction-and-loading`](../../../guides/data-platform/connectors/sql-and-dolphindb.md#sql-first-extraction-and-loading)
- [`docs/guides/data-platform/connectors/sql-and-dolphindb.md#dolphindb-in-database-transform`](../../../guides/data-platform/connectors/sql-and-dolphindb.md#dolphindb-in-database-transform)
- [`docs/guides/data-platform/ir-execution-architecture.md`](../../../guides/data-platform/ir-execution-architecture.md)
