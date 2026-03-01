# Extension Packaging - Proposed

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Orchestration Adapters](../03_ADAPTERS.md)

Key takeaways:

- Core packages remain small.
- Adapters and integrations are separate releases.
- Compatibility matrices document supported versions.

Packaging map:

| Area               | Packages                                                                                                                             | Notes        |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------ | ------------ |
| Core               | `di-effect-data`, `di-effect-orchestration`                                                                                          | core runtime |
| Orchestrators      | `di-effect-orchestration` modules: airflow, dagster, prefect, dolphinscheduler                                                       | adapters     |
| Compute/data       | `di-effect-dataframe` (Pandas/Polars/Arrow IO); `di-effect-distributed` (Dask/Ray); `di-effect-stream` (Kafka/RabbitMQ)              | compute      |
| Storage/connectors | `di-effect-db` (PostgreSQL/MySQL/MSSQL/DolphinDB/Redis/DuckDB); `di-effect-cloud` (S3/OSS/Blob); `di-effect-stream` (Kafka/RabbitMQ) | connectors   |
| Quality/metadata   | `di-effect-governance` (catalog/lineage/quality); `di-effect-dataeng` (ETL/quality/BI)                                               | governance   |
| Govern/ops         | `di-effect-observability`, `di-effect-governance`, `di-effect-orchestration`, `di-effect-ai` (optional)                              | ops          |

Example (connector helpers):

```python
from di_effect_db.postgres import create_postgres_connection
from di_effect_db.redis import create_redis_client
from di_effect_stream.kafka import create_kafka_consumer

pg = create_postgres_connection(
    "postgres://admin:ChangeMe_123!@host/db", connect_timeout=3
)
cache = create_redis_client(url="redis://host:6379/0")
consumer = create_kafka_consumer(["events"], bootstrap_servers="localhost:9092")
```

Notes:

- Keep adapters optional and versioned independently (ADR-020).
- Publish a compatibility matrix in core docs.
- Redis connector targets the Redis protocol; Redis-compatible engines (for example, Dragonfly) are
  supported when used as drop-in replacements and metadata still uses `redis`.
- The ecosystem plan treats io/sql/quality/catalog/lineage/sla/backfill/resource as future
  verticals.
- Until a surface area justifies a package, keep them as modules inside `di-effect-dataeng`,
  `di-effect-governance`, or `di-effect-orchestration` (see
  [Ecosystem Plan (Monorepo + Extensions)](../../../planning/00/01_ECOSYSTEM_PLAN.md)).
