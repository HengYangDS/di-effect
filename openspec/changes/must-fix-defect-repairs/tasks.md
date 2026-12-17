# Tasks

## 1. Core

- [x] 1.1 Bypass the cache when an argument cannot be serialized in `runtime/cache.py`. Done when
      two distinct lambdas passed to one cached function each run the function and get their own
      result, and the existing fallback test is updated to the new contract.
- [x] 1.2 Publish optional-import state on unexpected exceptions in `optional/core.py`. Done when a
      package whose import raises `KeyError` reports unavailable and a second access raises the
      dependency error without blocking.

## 2. Data platform

- [x] 2.1 Key single-file checkpoint stores by key, quote directory file names and write
      atomically in `checkpoints/stores/file.py`. Done when two keys in one single-file store keep
      separate payloads, `orders:cdc` and `orders_cdc` use different files, and no temporary file
      remains after a save.
- [x] 2.2 Validate columns before SQL, skip the delete for an empty overwrite batch, and run the
      overwrite delete and inserts in one transaction in `database/rdbms/sink.py`, adding
      `transaction()` to `SqlAlchemyExecutor` and `AdbcExecutor`. Done when an empty overwrite emits
      no statement, invalid columns emit no statement, and a failing insert leaves no partial
      overwrite.

## 3. Adapters

- [x] 3.1 Return a capacity slot on factory or keepalive failure, wake blocked waiters on close,
      and use a monotonic clock in `database/resource_pool.py`. Done when failing factories do not
      shrink the pool, a blocked acquire raises on close, and the pool's tests pass.
- [x] 3.2 Fix the identifier pattern in `database/sql/syntax/identifiers.py`. Done when
      `schema.table` is accepted and `a\b` is rejected.
- [x] 3.3 Decode the Redis key type to text whatever `decode` says in `cache/redis.py`. Done when
      `decode=False` with `include_types=("hash",)` returns the hash value.
- [x] 3.4 Expire L1 entries with their TTL and carry the L2 remaining lifetime on fill in
      `cache/redis.py`. Done when an entry past its TTL is a miss and an L2 hit enters L1 with a
      deadline.
- [x] 3.5 Forward `autocommit`, `db_kwargs` and `conn_kwargs` for a driver-specific ADBC DBAPI in
      `database/execution/adbc/connection.py`. Done when non-default options reach `connect`.
- [x] 3.6 Load the PostgreSQL pool submodule in `database/backends/postgres.py`. Done when a
      psycopg2-like package without a `pool` attribute still resolves `psycopg2.pool`.
- [x] 3.7 Keep query and fragment in the object-store key in `storage/object_store.py`. Done when
      `s3://bucket/reports/file#1.csv` yields the full key.
- [x] 3.8 Accept only numeric or boolean PRAGMA values in `database/sql/sqlite.py`. Done when a
      string value raises `ValueError`.
- [x] 3.9 Filter DolphinDB constructor keyword arguments by what the session class accepts in
      `database/dolphindb/sessions/factory.py`. Done when a class accepting one option still
      receives it alongside an unsupported option.
- [x] 3.10 Close SFTP transports and FTP clients on failure in `storage/sftp.py` and
      `storage/ftp.py`. Done when a failed connect, read or write closes the resource.

## 4. CLI

- [x] 4.1 Render missing and null audit fields as `unknown` in `resources/inspection.py`. Done
      when rows with a `None` field print a summary without error.
- [x] 4.2 Validate path components and confine pack mutation under the pack directory in
      `resources/packs/mutation.py` and `di_effect_stdlib/resources/paths.py`. Done when a name
      such as `../../x` is refused with no file written outside the pack.

## 5. Stdlib

- [x] 5.1 Reject `..` segments and require existing files for `file://` and absolute paths in
      `resources/resolver.py`. Done when a relative path escaping the root and a missing absolute
      path are refused.

## 6. Verification

- [x] 6.1 Run the affected packages' unit tests and the repository checks. Done when all pass.
- [x] 6.2 Run `openspec validate must-fix-defect-repairs --strict`. Done when valid.
