# Separation of Concerns - SQL-First

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_SQL_FIRST_EXTRACTION_AND_LOADING.md](../02_SQL_FIRST_EXTRACTION_AND_LOADING.md)

| Concern          | Owner    | Artifact     | Notes                      |
| ---------------- | -------- | ------------ | -------------------------- |
| Query logic      | Analyst  | `.sql` files | Versioned with code        |
| Credentials      | Platform | DI providers | Secrets externalized       |
| Execution policy | Adapter  | SqlExecutor  | Retries, timeouts, metrics |
| Sink mapping     | Platform | IO manager   | File or DB sinks           |
