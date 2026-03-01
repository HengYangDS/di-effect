# Data Platform Scenario Mapping

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [IR Execution Plan (Pipeline + Query IR + Audit
  Envelope)](../01_IR_EXECUTION_PLAN.md)

---

## Data Platform Scenario Mapping (MySQL -> DolphinDB -> Service)

The SQL-first extraction and loading flow remains the canonical path for MySQL to DolphinDB. IR
emission attaches to compile/export, and Query IR covers the SQL steps that map into DolphinDB SQL
during adapter translation. Unified service layers consume DolphinDB outputs while audit envelopes
tie results to IR hashes for governance.

References:

- `docs/ssot/guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/02_SQL_FIRST_EXTRACTION_AND_LOADING.md`
- `docs/ssot/guides/data-platform/04_CONNECTORS/03_SQL_DOLPHINDB/03_DOLPHINDB_IN_DATABASE_TRANSFORM.md`
- `docs/ssot/guides/data-platform/17_IR_EXECUTION_ARCHITECTURE.md`
