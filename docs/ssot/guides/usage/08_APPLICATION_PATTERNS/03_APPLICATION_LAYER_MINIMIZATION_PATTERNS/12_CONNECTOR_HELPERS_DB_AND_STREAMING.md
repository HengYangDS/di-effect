# 11.12 Connector Helpers - DB and Streaming

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**:
  [../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md](../03_APPLICATION_LAYER_MINIMIZATION_PATTERNS.md)

- **Example ID**: `APP-CONNECTOR-001`

- **Document references**: guides/data-platform/03_ADAPTERS.md

```python
from di_effect_db.postgres import create_postgres_connection
from di_effect_db.redis import create_redis_client
from di_effect_stream.kafka import create_kafka_consumer

pg = create_postgres_connection("postgres://admin:ChangeMe_123!@host/db")
redis = create_redis_client(url="redis://host:6379/0")
consumer = create_kafka_consumer(["events"], bootstrap_servers="localhost:9092")
```

**Notes**:

- Redis URLs can target Redis-protocol engines (for example, Dragonfly).
