# Integration Test Environment

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [../02_DEVELOPER_CHEATSHEET.md](../02_DEVELOPER_CHEATSHEET.md)

Integration tests and smoke scripts always run. By default they use deterministic stubs; set
`DI_EFFECT_IT_REAL=1` and provide env vars to enable real connectors.

| Env var                         | Purpose                                                 | Example                                                                                |
| ------------------------------- | ------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| DI_EFFECT_IT_REAL               | Enable real integration connectors (default uses stubs) | 1                                                                                      |
| DI_EFFECT_IT_POSTGRES_DSN       | PostgreSQL DSN                                          | postgres://admin:ChangeMe_123!@host:5432/db                                            |
| DI_EFFECT_IT_MYSQL_HOST         | MySQL host                                              | localhost                                                                              |
| DI_EFFECT_IT_MYSQL_USER         | MySQL user                                              | admin                                                                                  |
| DI_EFFECT_IT_MYSQL_PASSWORD     | MySQL password                                          | ChangeMe_123!                                                                          |
| DI_EFFECT_IT_MYSQL_DATABASE     | MySQL database                                          | app_db                                                                                 |
| DI_EFFECT_IT_MYSQL_PORT         | MySQL port                                              | 3306                                                                                   |
| DI_EFFECT_IT_MSSQL_DSN          | MSSQL DSN                                               | Driver=ODBC Driver 17 for SQL Server;Server=host;Databasee=db;UID=sa;PWD=ChangeMe_123! |
| DI_EFFECT_IT_DUCKDB_PATH        | DuckDB file path                                        | ./var/data/duckdb/warehouse.duckdb                                                     |
| DI_EFFECT_IT_REDIS_URL          | Redis URL                                               | redis://host:6379/0                                                                    |
| DI_EFFECT_IT_KAFKA_BOOTSTRAP    | Kafka bootstrap                                         | host:9092                                                                              |
| DI_EFFECT_IT_RABBITMQ_URL       | RabbitMQ URL                                            | amqp://admin:ChangeMe_123!@host:5672                                                   |
| DI_EFFECT_IT_DOLPHINDB_URL      | DolphinDB URL                                           | host:8848                                                                              |
| DI_EFFECT_IT_DOLPHINDB_USER     | DolphinDB user                                          | admin                                                                                  |
| DI_EFFECT_IT_DOLPHINDB_PASSWORD | DolphinDB password                                      | ChangeMe_123!                                                                          |

Notes:

- Integration tests do not skip; stubs are used unless `DI_EFFECT_IT_REAL=1` is set.
- E2E tests are deselected unless `DI_EFFECT_IT_REAL=1` and required service env vars are set.
- Optional dependencies must be installed for the corresponding connector.
- Redis URL can target Redis-protocol engines (for example, Dragonfly).
- See `.config/env/integration/.env.integration.example` for a template; RUN-41 in
  [05_RUNBOOK_REGISTRY.md](05_RUNBOOK_REGISTRY.md) reads
  `.config/env/integration/.env.integration.local` when present (fallback to repo root
  `.env.integration.local`).
- Use RUN-40 in [05_RUNBOOK_REGISTRY.md](05_RUNBOOK_REGISTRY.md) with `up --profile heavy` to start
  MSSQL/DolphinDB (optional but recommended for full coverage).

---
