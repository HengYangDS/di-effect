# Proposal: Place Connector Clients In The Adapters Package

## Why

This Change carries the second entry of U18 that group A of `ruling-and-code-repairs` deferred: the
pipeline connectors of `di-effect-data` (decision 10). The owner decided on 2026-12-01 where the line
runs: `di-effect-adapters` holds the code that loads a backend's client or opens the connection to it,
and a domain package keeps the semantics over a client it is given. Read on 2026-12-01 at `dev` commit
`a68bb6bf9`:

- `di-effect-data` builds five kinds of client itself. Its FTP module creates an `ftplib.FTP`,
  connects and logs in; its SFTP module loads paramiko, opens a transport and an SFTP client; its HTTP
  source sends each request through urllib or httpx; its RDBMS connector opens a SQLite file when no
  SQLAlchemy executor is given; and `di_effect_data.io.storage.filesystem` binds fsspec. The S3 and
  OSS clients, which the same object-store handlers call, already live in `di-effect-adapters`, as do
  the broker clients since group D.
- The data registry declares httpx, paramiko and fsspec, and a record for FTP without a distribution;
  the data manifest holds the extras `api`, `sftp` and `fsspec`.
- DR-0040 and DR-0041 still state the provider rule in words that the code does not hold, and the
  rows of theirs that the Change `decision-record-amendments` listed wait for this Change, so that
  each record is amended once.

## What Changes

- **BREAKING** `di-effect-adapters` gains `storage.ftp` (`read_ftp_object`, `write_ftp_object`),
  `storage.sftp` (`read_sftp_object`, `write_sftp_object`), `storage.filesystem` (`filesystem_for`,
  `open_file`, `open_files`), `network.http` (`send_http_request` and the transport-neutral
  failures that a caller retries on) and `database.backends.sqlite` (`create_sqlite_connection`). The
  modules `di_effect_data.io.connectors.network.ftp`, `.network.sftp` and
  `di_effect_data.io.storage.filesystem` leave; the object-store handlers, the HTTP source and the
  SQLite fallback of `di-effect-data` call the adapters functions, and the fallback keeps its reads
  and writes.
- The HTTP source keeps its request plan, its payload decoding and its retry loop, which the
  `source.retry.*` metadata keys configure; only the single request moves.
- The adapters registry gains records for paramiko (`sftp`), httpx (`httpx`) and fsspec (`fsspec`),
  with extras of those names. **BREAKING** the data registry loses its `api`, `sftp`, `fsspec` and
  `ftp` records and the `network` kind; with FTP, its one record without a distribution, the record's
  package becomes required, and `package_dependency_ids`, `require_data_runtime_dependency` and
  `data_runtime_dependency_available` leave with their last callers. FTP and SQLite, from the
  standard library, need no record in `di-effect-adapters`.
- **BREAKING** the data extras `api` and `sftp` become install aliases of
  `di-effect-adapters[httpx]` and `di-effect-adapters[sftp]`; the data extra `fsspec` leaves, since no
  data module uses fsspec any more.
- Behaviour is kept: the injection keywords (`ftp_class`, `client`, `paramiko_module`,
  `httpx_module`, `fsspec_module`), the URI and parameter checks with their messages, the terminal
  error of each transport, and when each client is closed.
- DR-0040 and DR-0041 state the placement rule as the owner decided it, and every row of theirs that
  `decision-record-amendments` listed is amended in the same pass.
- The guides, the package READMEs and the changelog say where each client is.

Out of scope: the clients of a domain's own service, which decision 10 keeps in their packages (the
Dask and Ray clients of `di-effect-data`, the OpenMetadata and OpenLineage clients of
`di-effect-governance`, the orchestrator platforms, the observability plugins); the two checkpoint
stores of `di-effect-data`, which run statements through the DB-API helpers of `di-effect-adapters`
or take a client; and its Delta table module, a format library that the owner placed with the data
platform although it reaches an object store through its own I/O (design, decision 1).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. No accepted requirement names these modules, their package or their extras.

## Impact

- Public modules: the three data modules above leave, and five adapters modules arrive. Every caller
  in the repository is data's object-store source and sink, its HTTP source, its RDBMS
  connector, and the tests; no example or other package imports them.
- Extras: `di-effect-data[api]` and `di-effect-data[sftp]` install the same libraries as before
  through `di-effect-adapters`, a main dependency of `di-effect-data`; `di-effect-data[fsspec]` is
  refused by an installer that checks extras. `uv.lock` records the new extras; no third-party
  version changes.
- Errors: a missing fsspec names the adapters module as its feature, and a missing httpx names
  `httpx` in place of `api`; a missing paramiko names `sftp`, as before. The messages are unchanged.
- Files: the modules and tests above, both integration registries and their tests, both manifests and
  their extras tests, `uv.lock`, `docs/guides/data-platform/connectors.md`,
  `docs/guides/data-platform/ecosystem-integration-mechanisms.md`, both package READMEs,
  `packages/README.md`, DR-0040, DR-0041 and its appendix, the changelog; the proposal of
  `ruling-and-code-repairs`, amended in a commit of its own.
