# Proposal: Repair the Confirmed Must-Fix Defects

## Why

An independent audit of the repository confirmed 17 defects in shared code. Each has a concrete
failure case: wrong results from cache-key collisions, hangs after an unexpected import error, data
loss from non-atomic or mis-keyed writes, leaked capacity and resources, SQL built from unchecked
input, dropped connection options, and paths that escape their directory. Callers across the
repository inherit them. This Change repairs those 17 defects, each with a regression test that
fails before its fix.

## What Changes

- **Core cache.** A cached function with an argument that cannot be serialized bypasses the cache
  instead of building a key from the argument's type name, which made two distinct lambdas share a
  key.
- **Core optional imports.** An unexpected exception during an optional package import marks it
  broken and releases waiters; an interrupt resets the attempt so a later access retries.
- **File checkpoint store.** A single-file store is keyed by checkpoint key; directory stores name
  each file with a quoted key so `orders:cdc` and `orders_cdc` no longer collide; writes are atomic.
- **RDBMS sink.** Columns are validated and empty batches return before any SQL runs; an overwrite
  deletes and inserts in one transaction.
- **Database resource pool.** A failed factory or keepalive refresh returns its capacity slot; close
  wakes blocked waiters; idle time uses a monotonic clock.
- **SQL identifiers.** Dotted names such as `schema.table` are accepted and backslashes rejected.
- **Redis snapshot.** The key type is decoded to text whatever `decode` says, so `decode=False`
  still recognizes hashes and other types.
- **Hybrid cache L1.** L1 entries expire with their TTL, and an L2 hit enters L1 with the L2
  entry's remaining lifetime.
- **ADBC connection.** With a driver-specific DBAPI and no `driver`, `autocommit`, `db_kwargs` and
  `conn_kwargs` are forwarded.
- **PostgreSQL pool.** `psycopg2.pool` is loaded when the driver package does not expose it as an
  attribute.
- **Object-store URI.** Query and fragment characters stay part of the key.
- **SQLite PRAGMA.** A PRAGMA value must be a boolean or number; a string such as
  `1; DROP TABLE users` is rejected.
- **DolphinDB session.** Constructor keyword arguments are filtered by what the `Session` class
  accepts, so an unsupported option no longer drops every other option.
- **SFTP and FTP.** The transport, client and connection are closed when connecting or reading
  fails.
- **CLI resource audit.** A missing or null field value is reported as `unknown` instead of
  failing the summary.
- **CLI pack mutation.** Path components are validated and the target must stay inside the pack
  directory under the project root.
- **Resource resolver.** Relative paths with `..` are rejected and `file://` and absolute paths must
  exist.

Out of scope: the audit's other findings, new features, and changes to public behaviour not named
above.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The Change repairs existing behaviour; no requirement changes.

## Impact

- `di-effect-core`: `runtime/cache.py`, `optional/core.py`.
- `di-effect-data`: `checkpoints/stores/file.py`, `io/connectors/database/rdbms/sink.py`.
- `di-effect-adapters`: `database/resource_pool.py`, `database/sql/syntax/identifiers.py`,
  `cache/redis.py`, `database/execution/adbc/connection.py`, `database/execution/adbc/executor.py`,
  `database/sqlalchemy/execution.py`, `database/backends/postgres.py`,
  `storage/object_store.py`, `database/sql/sqlite.py`,
  `database/dolphindb/sessions/factory.py`, `storage/sftp.py`, `storage/ftp.py`.
- `di-effect-cli`: `resources/inspection.py`, `resources/packs/mutation.py`.
- `di-effect-stdlib`: `resources/paths.py`, `resources/resolver.py`.
- Unit tests under `tests/unit/` for each package above.
