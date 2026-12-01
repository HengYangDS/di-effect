# di-effect-adapters

Canonical shared adapter substrate for provider-specific backend bindings in di-effect.

---

## Scope

- `di_effect_adapters.database`: SQL helpers, connection pooling, engines, sessions, and
  database-specific adapters.
- `di_effect_adapters.storage`: object-store payload helpers, cloud credentials, the S3, OSS, FTP
  and SFTP object helpers, and the fsspec filesystem helpers.
- `di_effect_adapters.network`: one HTTP request through urllib or httpx.
- `di_effect_adapters.cache`: cache-backed adapter integrations such as Redis.
- `di_effect_adapters.messaging`: Kafka consumer and producer factories, the RabbitMQ connection
  factory, and transport-backed event publication and persistence adapters.

---

## Usage

```python
from di_effect_adapters.database.sql.builders.statements import build_select_sql
from di_effect_adapters.storage.s3 import read_s3_object
```

Import explicit submodules; the package root exports no public API.

---

## Optional extras

- `kafka`
- `boto3`
- `dolphindb`
- `duckdb`
- `adbc`
- `sqlalchemy`
- `mssql`
- `mysql`
- `oss`
- `postgres`
- `rabbitmq`
- `redis`
- `sftp`
- `httpx`
- `fsspec`
- `all` (union of extras)

See [`pyproject.toml`](pyproject.toml) for exact requirements.

---

## Release history

- [CHANGELOG.md](../../CHANGELOG.md)
- [docs/operations/release/README.md](../../docs/operations/release/README.md)

---

## Docs

- [docs/README.md](../../docs/README.md)
- [DR-0041][decision-package-ontology]

[decision-package-ontology]: ../../docs/decisions/dr-0041-mece-package-ontology-and-extension-modes.md
