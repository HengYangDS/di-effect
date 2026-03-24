# Data Platform Scenario Mapping

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [IR Execution Plan (Pipeline + Query IR + Audit
  Envelope)](../01-ir-execution-plan.md)

---

## Data Platform Scenario Mapping (MySQL -> DolphinDB -> Service)

The SQL-first extraction and loading flow remains the canonical path for MySQL to DolphinDB. IR
emission attaches to compile/export, and Query IR covers the SQL steps that map into DolphinDB SQL
during adapter translation. Unified service layers consume DolphinDB outputs while audit envelopes
tie results to IR hashes for governance.

References:

- docs/guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/sql-first-extraction-and-loading.md
- docs/guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/dolphindb-in-database-transform.md
- `docs/guides/data-platform/ir-execution-architecture.md`
