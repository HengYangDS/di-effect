# di-effect-db

Database provider helpers for di-effect.
<<<<<<< HEAD

Provider-neutral adapter lifecycle primitives now live in
[`di-effect-adapters`](../di-effect-adapters/README.md); `di-effect-db` remains the staging host
for database-specific residue.
||||||| cdf0a5b61
Database session helpers for di-effect.
---
>>>>>>> dev

Provider-neutral adapter lifecycle primitives now live in
[`di-effect-adapters`](../di-effect-adapters/README.md); `di-effect-db` remains the staging host
for database-specific residue.

---

## Modules

- `di_effect_db.dolphindb`
- `di_effect_db.duckdb`
- `di_effect_db.mssql`
- `di_effect_db.mysql`
- `di_effect_db.postgres`
- `di_effect_db.redis`
- `di_effect_db.sessions`
- `di_effect_db.sql`
- `di_effect_db.sqlalchemy`

---

## Usage

```python
import di_effect_db.dolphindb
```

Import explicit submodules; the package root exports no public API.

---

## Optional extras

- `dolphindb`
- `duckdb`
- `mssql`
- `mysql`
- `postgres`
- `redis`
- `sqlalchemy`
- `all` (union of extras)

See [`pyproject.toml`](pyproject.toml) for exact requirements.

---

## Docs

- [docs/README.md](../../docs/README.md)
- [docs/guides/reference/quick-reference.md](../../docs/guides/reference/quick-reference.md)
