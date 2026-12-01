# Design: Place Connector Clients In The Adapters Package

## Context

See `proposal.md` for why and what. The facts below were read on 2026-12-01 at `dev` commit
`a68bb6bf9`; the inventory that this design rests on cites each by file and line.

- FTP. `io/connectors/network/ftp/client.py` parses the URI, creates `ftplib.FTP` (or takes the
  `ftp_class` given, a class or an instance), connects, logs in and sets passive mode; `io.py` sends
  `RETR` or `STOR` and calls `quit()`. The FTP and SFTP modules import their scheme constants from
  `di_effect_data.io.connectors.semantics`.
- SFTP. `io/connectors/network/sftp/client.py` loads paramiko through the data registry, opens a
  `Transport` and an `SFTPClient`, or takes the `client` given; `io.py` reads or writes and closes the
  client and the transport it opened, in a `finally`.
- HTTP. `io/connectors/network/api/source.py` resolves the request plan (`plan.py`), sends one request
  through urllib or httpx in a retry loop, and decodes the payload (`payload.py`). The loop retries a
  status in the plan's set and the network errors (`OSError` and four httpx classes) until the last
  attempt; a terminal urllib status ends with the original `HTTPError`, a terminal httpx status with
  `RuntimeError("api request failed with status N")`, a terminal network error with itself.
- fsspec. `io/storage/filesystem.py` binds `fsspec.filesystem`, `fsspec.open` and
  `fsspec.open_files`; no package module calls it.
- SQLite. The RDBMS connector of `di-effect-data` falls back to a SQLite file when no SQLAlchemy
  executor is given: `io/connectors/database/rdbms/_sqlite.py` calls `sqlite3.connect`, sets
  `sqlite3.Row` as the row factory, and runs its reads and writes. `create_duckdb_connection` of
  `di_effect_adapters.database.backends` is the precedent for a database connection.
- Precedent. `di_effect_adapters.storage.s3` and `.oss` read and write an object by URI, with a
  client given or built from parameters; the object-store handlers of `di-effect-data` call them and
  decode or encode the payload. Group D moved the broker clients the same way (its design, decision
  14), and the data extra `kafka` became an alias of `di-effect-adapters[kafka]`, checked by
  `tests/unit/di_effect_data/test_package_extras.py`.
- Layers. The import contract `product-layers` puts `di_effect_data` above `di_effect_adapters`, so
  adapters code imports nothing of `di_effect_data`.
- Registries. An adapters record requires a distribution; a data record may have none, and the FTP
  record is the only one without.

## Goals / Non-Goals

Goals: every line that loads a client of a database, transfer or storage backend or an HTTP source,
or opens a connection to one, sits in `di-effect-adapters`; `di-effect-data` keeps the connector
semantics over those clients; each vendor is declared once; DR-0040 and DR-0041 state the rule and
are amended once.

Non-goals: a change of connector behaviour; the clients that decision 10 keeps with their domain;
the Delta table module and the checkpoint stores.

## Decisions

### 1. The rule: who builds the client

The owner decided on 2026-12-01 to draw the line by who builds the client: `di-effect-adapters` holds
the code that loads a backend's client library or opens the connection, and a domain package keeps
the semantics over a client it is given. Decision 10 still settles which clients count: the clients
of a domain's own service (Dask and Ray, OpenMetadata and OpenLineage, the orchestrators, the
observability plugins) stay in that domain's package, and the rule speaks of the backends that
several domains reach, which hold or carry data: databases, object stores, file transfer, HTTP
sources, caches and brokers. Under it the PostgreSQL and Redis checkpoint stores stay in
`di-effect-data`: one runs statements through the DB-API helpers of `di-effect-adapters`, the other
takes a client. So does the Delta table module: a data library whose subject is a format, like
PyArrow, stays with the data platform even where it reaches an object store through its own I/O for
a remote path, as `deltalake` does with storage options. The owner placed Delta Lake there in the
same decision. fsspec moves (decision 4), because a filesystem client is all that it is.

### 2. The seam: URI to bytes moves, decoding stays

Each FTP and SFTP function moves whole, client resolution and byte transfer together, as
`read_s3_object` and `write_s3_object` hold both: the transfer is a call on the client, and the
handlers above it hold the semantics (the source format, the sink format, the registration). The
moved modules are `di_effect_adapters.storage.ftp` (`read_ftp_object`, `write_ftp_object`) and
`di_effect_adapters.storage.sftp` (`read_sftp_object`, `write_sftp_object`), with their signatures,
checks, messages and closing kept; the client resolvers become private helpers of their modules, as
`_resolve_s3_client` is, because no caller outside them uses them. The scheme is a literal of the
module, as in `storage.s3`. The alternative, moving only client construction and keeping the transfer
in data, would leave data calling `retrbinary` and `getfo` on a vendor object; the S3 precedent puts
both in one function, so this Change follows it.

### 3. The HTTP request moves; the retry stays with its policy

`di_effect_adapters.network.http` holds one public function,
`send_http_request(method, url, *, headers, body, timeout, transport, httpx_module)`, which sends one
request through urllib or httpx and returns the body as bytes, and the failures a caller retries on.
`HttpStatusError` is raised for a status of 400 or more by either transport; it carries
`status_code` and, for urllib, urllib's own `HTTPError` as its cause.
`http_network_errors(*, transport, httpx_module)` returns the network error types of that transport.
The module loads httpx through the adapters registry, so the data source imports nothing of either
transport. The retry loop, its delays and its status set stay in
`di_effect_data.io.connectors.network.api.source`: they are the policy that the `source.retry.*`
metadata keys and the policy registry declare, so they are semantics; DR-0036 keeps its sentence that
the HTTP source keeps its own retry. Each terminal error is kept: on the last status failure the loop
raises the cause when there is one (urllib's original `HTTPError`) and otherwise the same
`RuntimeError` text as before (httpx), and a network error goes as itself. The loop raises after
leaving the handler, so urllib's error gains no context, as it gained none before. The tests that
patch `urlopen` by module path now patch it in the adapters module; `time.sleep` and
`random.random` stay with the loop.

The package `network` is new in `di-effect-adapters`; HTTP is neither storage nor messaging.
Putting the request in `storage` was the alternative; it would name an HTTP source a store.

### 4. fsspec moves whole

`di_effect_adapters.storage.filesystem` holds `filesystem_for`, `open_file` and `open_files`, as they
are; its missing-dependency error names that module as its feature. No product code calls it today;
retiring it was the alternative, which would drop a public capability that the data README lists,
so it moves.

### 5. One record per vendor, in the adapters registry

The adapters registry gains `sftp` (paramiko, extra `sftp`) and `fsspec` (fsspec, extra `fsspec`)
under the kind `storage`, beside boto3 and oss2, since their modules read and write objects in
`storage`, and `httpx` (httpx, extra `httpx`) under a new kind `network`; the extras take the names
that the precedent's extras take, a vendor or a protocol. The data registry loses its `api`, `sftp`,
`fsspec` and `ftp` records and its `network` kind. FTP gets no adapters record, because adapters
records name a distribution and the standard library has none; with the FTP record gone, every data
record has one, so the data record's `package` becomes required and `package_dependency_ids` leaves
with the test that pinned the FTP record. The data resolvers `require_data_runtime_dependency` and
`data_runtime_dependency_available` lose their last callers, the moved SFTP and HTTP code, and leave
with them.

### 6. Aliases where a data user installs by name

The data extras `api` and `sftp` stay as install aliases, `di-effect-adapters[httpx]` and
`di-effect-adapters[sftp]`, as `kafka` is: a reader of an HTTP or SFTP source installs them by the
connector's name. The extras test of the data manifest generalizes its alias set into a mapping from
the data extra to the adapters extra it installs, and checks that each target is an extra that an
adapters record declares. The data extra `fsspec` leaves without an alias: no data module uses
fsspec, and an alias would name a capability the package does not have. The `services` group of the
root manifest needs none of them; the `test` group keeps `httpx` for the tests that build httpx
responses.

### 7. DR-0040 and DR-0041, amended once

Both records state the rule of decision 1 in the words of the owner's decision and list where each
kind of client lives. Every row that `decision-record-amendments` listed for them is amended in the
same pass, with the text its inventory proposed, corrected where the code moved since: in DR-0040 the
machine invariant on the workspace glob and the import contracts (40-3), the withdrawn tracks and
roles (40-4, 40-5), the placement rule (40-6) and DR-0020's relation (40-7); in DR-0041 the
enforcement constraint and its risk row (41-1), the nine hosts (41-2), `RepoOS` and `DocOS` (41-3),
the core's scope (41-4), the withdrawn strata, skeleton and waves (41-5 to 41-7), the appendix
(41-8, 41-9), the roles and the CLI surface (41-10, 41-11) and the provider list (41-12). Each record
gets one dated change-table line.

### 8. The SQLite connection moves too

The owner decided on 2026-12-01 that the SQLite fallback falls under the same rule.
`di_effect_adapters.database.backends.sqlite` holds `create_sqlite_connection(database)`, which
opens the file named as given and sets `sqlite3.Row` as the row factory, beside
`create_duckdb_connection`; the fallback's reads and writes, its statements and its checks stay in
`di-effect-data`, which no longer imports `sqlite3`. The function refuses an empty name, which the
fallback refuses first with its own messages, and does not strip the name, so a padded or blank name
opens the file it opened before. The write path now gets the same row factory; it reads no row, so
nothing it does changes. SQLite is in the standard library, so it has no registry record.

## Who Relies On What Changes

- Code: the object-store source and sink of `di-effect-data`, its HTTP source and the SQLite
  fallback of its RDBMS connector; the two registries.
- Tests: the FTP, SFTP and HTTP connector tests, the fsspec tests, the SQLite backend test and the
  RDBMS connector tests (`test_rdbms.py`, `test_rdbms_register.py`), both registry tests, the data
  extras test, the adapters import smoke test.
- Examples: the object-store example passes `ftp_class` to `register_object_store_io`, whose keyword
  stays.
- Pages: `docs/guides/data-platform/connectors.md` (the extras column and the factories table),
  `docs/guides/data-platform/ecosystem-integration-mechanisms.md`, the READMEs of
  `di-effect-adapters`, `di-effect-data` and `packages/`, the changelog.
- Other Changes: the proposal of `ruling-and-code-repairs`, which records that the second entry of
  U18 left it.

## Files Shared With Other Changes

- `tooling-core-runtime-convergence`: `CHANGELOG.md`, and its deltas of `package-isolation`, which
  retire the kernel grammar that DR-0041 withdraws here.

## Risks / Trade-offs

- A caller outside the repository that imports the three removed data modules or asks the data
  registry for `api`, `sftp`, `fsspec` or `ftp` fails → 0.5.0 is a breaking release; the changelog
  names each removal with its replacement.
- `di-effect-data[fsspec]` is refused by an installer that checks extras → the changelog says to
  request `di-effect-adapters[fsspec]`.
- A missing httpx reports the feature `httpx` in place of `api` → the message names the distribution
  as before; only the context field changes.

## Migration Plan

Nothing is migrated: the release notes of 0.5.0 carry the new import paths and extras.

## Open Questions

None. The SQLite fallback, which the check of 2026-11-28 did not name, went to the owner and is
decision 8.
