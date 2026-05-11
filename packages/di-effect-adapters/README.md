# di-effect-adapters

Canonical shared adapter substrate for provider-specific backend bindings in di-effect.

---

## Scope

- `di_effect_adapters.database`: SQL helpers, connection pooling, engines, sessions, and
  database-specific adapters.
- `di_effect_adapters.storage`: object-store payload helpers, cloud credentials, S3, and OSS
  adapters.
- `di_effect_adapters.cache`: cache-backed adapter integrations such as Redis.
- `di_effect_adapters.messaging`: transport-backed event publication and persistence adapters.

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
- `redis`
- `all` (union of extras)

See [`pyproject.toml`](pyproject.toml) for exact requirements.

---

## Release history

- [docs/operations/release/CHANGELOG.md](../../docs/operations/release/CHANGELOG.md)
- [docs/operations/release/README.md](../../docs/operations/release/README.md)

---

## Docs

- [docs/README.md](../../docs/README.md)
- [ADR-041][ref-1]

[ref-1]: ../../docs/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md
