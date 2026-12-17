# Design: Repair the Confirmed Must-Fix Defects

## Context

The audit's 17 must-fix findings sit in shared helpers that many callers use. Each is a local
defect with a known failure case, so each fix is kept at its semantic owner and paired with one
regression test that fails before the fix. The Change changes no requirement; it repairs the code
that already claims that behaviour.

## Goals / Non-Goals

- Goal: each of the 17 confirmed defects is fixed at the shared function that owns it.
- Goal: each fix has a regression test that fails on the old code.
- Non-goal: the audit's other findings, refactors, new options or new public abstractions.
- Non-goal: changing interfaces beyond what a fix requires.

## Decisions

### D1. Unserializable cache arguments bypass the cache

`_serialize_arg` falls back to the argument's type name when pickling fails, so two distinct
lambdas or locks produce the same key and the second caller receives the first caller's result.
The serializer now raises a private `_UncacheableArgumentError`, and both cached wrappers (sync and
async) call the function directly when key generation raises it. Value equality cannot be proven
for such arguments, so not caching is the only correct answer. Rejected: hashing `repr` or `id`
(`repr` of a lambda includes the same constant address across runs only by accident, and `id` never
repeats, so both are wrong in different ways).

### D2. Optional import state is always published

When an optional package's import raises an exception outside the expected set (for example
`KeyError` or `SyntaxError`), the state stayed `importing=True` with its event unset, and every
later access waited forever. `Exception` is now caught as a broken package with the existing error
shape, and a `finally` block publishes the state and sets the event under the lock. When the
interrupted exception is a `BaseException` that is not an `Exception` (interrupt), the state resets
`importing` and sets the event so a later call retries. Rejected: catching `BaseException` as a
broken package, which would cache an interrupt as a permanent failure.

### D3. Checkpoint file store keys, quotes and writes atomically

A path with a suffix is one JSON object mapping checkpoint keys to payloads (`{<key>: <payload>}`),
read and updated under the file; a directory path holds one file per key named from
`urllib.parse.quote(key, safe="")` plus `.json`, so keys that differ only in punctuation stay
distinct. Both are written through a temporary file in the same directory, flushed and fsynced,
then replaced with `Path.replace`. A single-file store written by an earlier version does not hold
the keyed shape; a lookup then finds no entry and returns `None`, which restarts the job from its
source. Checkpoints are restart state, not durable records, so no migration is added.

### D4. RDBMS overwrite validates first and runs in one transaction

Columns are derived and validated before any statement runs; an empty batch returns `0` before the
delete, so it can no longer empty the table. Delete and inserts run in one transaction.
`SqlAlchemyExecutor` gains `transaction()`, a context manager that opens `engine.begin()` and
yields an executor bound to that connection (`connection` field); a nested call reuses the bound
connection. `AdbcExecutor.transaction()` yields itself and commits, or rolls back, through the
connection's DBAPI methods when they exist. The sink uses `transaction()` when the executor has it
and falls back to sequential `execute_sql` calls for executors that expose only `execute_sql`.
The sqlite fallback already commits once (`_write_sqlite_rows`) and is unchanged.

### D5. Resource pool tracks capacity under one condition

The pool is rewritten around one `threading.Condition` and a LIFO list of idle `(resource,
last_used)` entries; idle age uses `time.monotonic()`. A factory failure in both the create path
and the keepalive refresh path decrements the created count and notifies waiters before
re-raising. `close()` marks the pool closed, clears the idle list and calls `notify_all()`, so
blocked `acquire` calls raise instead of waiting forever; releases that arrive after close close
the resource. Closing a resource happens outside the lock.

### D6. SQL identifier pattern

`_IDENTIFIER_RE` used `\\.` in a raw string, matching a literal backslash followed by any
character instead of a dot. It becomes `\.`; dotted names are accepted and backslashes rejected.

### D7. Redis snapshot decodes the key type to text

The key type is always decoded to text before matching; `decode` keeps governing the returned keys
and values only. With `decode=False` and bytes replies, the type used to become `"b'hash'"`, which
matched no branch and fell through to `GET` on a hash.

### D8. HybridCache L1 honors TTL

L1 stores `(value, deadline)` with a monotonic deadline (`None` for no expiry); an expired entry is
a miss and is removed. On an L2 hit, the cache asks L2 for the remaining lifetime through a new
`RedisCache.ttl(key)`, which returns remaining seconds, `0` when the key is gone, and `None` when it
has no expiry. The L1 entry gets the same remaining lifetime, not an unlimited one.

### D9. ADBC driver-specific connect forwards options

With `driver=None`, `connect` passes `db_kwargs`, `conn_kwargs` and `autocommit` when they are
non-default (`autocommit=True`, non-empty mappings); the URI stays the positional argument. Defaults
stay omitted so a plain DBAPI `connect(uri)` keeps working and existing calls are unchanged.

### D10. PostgreSQL pool loads its submodule

When the driver comes from the optional dependency (`module=None`) and the package has no `pool`
attribute, `create_postgres_pool` imports `psycopg2.pool` by the submodule name of the resolved
driver. An explicitly passed `module` keeps attribute lookup only, so a module without a pool still
raises `AttributeError` as its tests require.

### D11. Object-store URI splits on the prefix

`parse_object_store_uri` checks the `<scheme>://` prefix, splits the remainder at the first `/`
into bucket and key, and returns the key verbatim. `urlparse` dropped query and fragment, so
`s3://bucket/reports/file#1.csv` resolved to the wrong key.

### D12. SQLite PRAGMA values are numbers or booleans

`build_sqlite_pragma` accepts only `bool`, `int` and `float` values (booleans render as `1`/`0`);
any other value raises `ValueError`. PRAGMA values are not quoted, so a free-form string could
append a second statement.

### D13. DolphinDB constructor options are filtered, not all dropped

`_instantiate_session` passes only the keyword arguments the session class accepts, obtained from
the same accepted-name inspection the factory already uses. When the factory accepts arbitrary
keywords (or its signature cannot be inspected), all options pass. `_connect_session` keeps its
existing handling.

### D14. SFTP and FTP close on failure

SFTP: after the transport is created, the connector call and `from_transport` run under a `try`
whose failure closes the transport before re-raising. FTP: the client is created with a helper that
calls `quit()` on any failure path (login, read, write), and `quit()` still runs on success.

### D15. Resource audit renders null as unknown

The audit maps a missing field and a JSON `null` to `"unknown"` (other falsy values such as `0`
or `false` stay as they are), counts by the rendered text and formats that text, so a null or a
non-scalar value no longer raises `TypeError` or `TypeError: unhashable type`.

### D16. Pack mutation validates parts and confines the target

`di_effect_stdlib.resources.paths` rejects a path component that contains a separator or is `.`
or `..` for `name`, `type`, `scope`, `domain` segments, `dialect` and `filename`. The mutation
path additionally validates the pack name and requires the resolved pack directory under the
project root and the resolved target under the pack directory before writing.

### D17. Resource resolver rejects escaping paths and requires existing files

`_normalize_rel_path` rejects `..` segments; a relative candidate must resolve under the root.
`file://` and absolute paths must exist and raise `FileNotFoundError` when they do not. A path can
no longer name a file outside the resource root or have a missing file silently pass through
resolution.

## Risks / Trade-offs

- Changing the single-file checkpoint store layout means a pre-existing single-file checkpoint is
  read as absent for its key. Checkpoints are restart state; the job repeats from the source.
- The pool rewrite changes private attributes (`_queue`, `_created`) that some unit tests patch;
  those tests are updated to the condition-based state.
- `HybridCache.l1_cache` now stores `(value, deadline)` tuples instead of bare values; one test
  asserts the attribute directly and is updated.
- `build_sqlite_pragma` now rejects string values. No caller in the repository passes one.

## Verification

Each fix carries a regression test that fails on the base commit. The affected packages' unit
tests, the repository's checks, `openspec validate --strict`, and the full proof of the archive
head pass under ETHOS.
