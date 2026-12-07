# Design

## Context

See `proposal.md` — Why, and `specs/research-lake/spec.md` for the obligations. This section holds
only the constraints that shape the approach.

- DuckLake has no Python distribution. Its entire surface is SQL executed by DuckDB: `ATTACH
  'ducklake:<backend>:…' AS <alias>`, `AT (VERSION => …)` / `AT (TIMESTAMP => …)`, and the
  `snapshots()` table function. A wrapper therefore adapts one engine's SQL, not a library API.
- The `ducklake` *extension* is installed and loaded by DuckDB itself (`INSTALL ducklake; LOAD
  ducklake;`), so it is a runtime artefact of the engine, not a package this repository can pin.
- The catalog connection string is configuration and may embed a credential — the pilot's did.
- `uv.lock` already resolves `duckdb` 2.0.1 (sdist uploaded 2026-11-20). The optional-package
  catalog in `di_effect_core.optional._catalog.packages` still records `1.5.3`, so the two
  disagree today.
- The existing storage surface is one module per format: `io/storage/delta.py` owns Delta, holds its
  optional dependency through `data_runtime_optional_dependency`, and declares no version fact of
  its own. A DuckLake module joins it rather than a generic lakehouse module replacing both.
- The measured engine behaviours this design relies on are recorded in
  `build/evidence/platform-selection/2026-12-07-lakehouse-design.md`; they are not restated here.
  Four further behaviours were measured while writing this design, against a throwaway catalog:
  - `snapshots()` returns the **catalog's** history, not a table's: its columns are `snapshot_id`,
    `snapshot_time`, `schema_version`, `changes`, `author`, `commit_message`, `commit_extra_info`,
    and the `changes` value for an inlined insert names a file id, not a table. A per-dataset
    snapshot list therefore cannot be derived from it.
  - The engine already refuses what it cannot resolve: `AT (VERSION => 999)` raises
    `No snapshot found at version 999`, a future timestamp raises `Cannot time travel to a future
    timestamp`, and a timestamp before the first snapshot raises `No snapshot found at timestamp …`.
  - `CREATE OR REPLACE TABLE … AS SELECT …` works on a catalog table, so a whole-dataset replace is
    one statement.
  - Two autocommit statements do not conflict: two concurrent replacements both succeed, because
    each re-reads the catalog when it starts. Only two transactions that each read before the other
    commits collide.
  - A `BEGIN` inside an open transaction aborts the caller's transaction, and a later `COMMIT`
    then silently discards its staged rows. `con.begin()` behaves the same.

## Goals / Non-Goals

**Goals:**

- One module that owns the research zone's dataset semantics and can be used without knowing
  DuckLake's SQL: attach a catalog, write a dataset, read it at the current or a named snapshot,
  list or resolve snapshots.
- Every obligation in the spec reachable from Python, including the two that the engine does not
  give for free: an unknown snapshot is refused with its identifier named, and a write is one
  transaction so a conflict surfaces at commit.
- Configuration-only: catalog, data path, dataset name and alias are arguments; nothing is compiled
  in, and no message ever repeats the catalog string.
- The module fits the existing dependency mechanism, so importing `di_effect_data` without the extra
  still works and a missing `duckdb` fails at the call with the repository's usual message.

**Non-Goals:**

- Provisioning. Creating the Postgres catalog, running it, and the factor export job belong to the
  platform's own change; this change only reaches an existing catalog.
- Dataset DDL. Creating and altering tables stays with the provisioner; the module writes to and
  reads from a dataset that exists.
- A lakehouse abstraction over Delta and DuckLake. There is one caller and one format in this
  phase; the seam where a second format would join is named under D1, not built.
- Extension management. `INSTALL` / `LOAD` are DuckDB's, with their own cache and network needs.
- Arrow-to-pandas or Arrow-to-polars conveniences. Arrow is the boundary (D4).

## Decisions

### D1 — A format module beside the Delta one, not a lakehouse protocol

`di_effect_data.io.storage.ducklake` mirrors `delta.py`: a module docstring with
Responsibility/Usage/Boundary, the optional dependency resolved through
`data_runtime_optional_dependency`, argument checks through `normalize_non_empty_str`, and no
version constant of its own.

*Alternative considered:* a `LakehouseDataset` protocol with Delta and DuckLake implementations.
Rejected for this phase: with one implementation the protocol's only consumer is its own test, and
its shape would be guessed from a single case. Where the extension would join: a caller that needs
the same four operations over a second format introduces the protocol, and both modules become its
implementations — the module functions stay as they are and the protocol delegates to them.

Before writing the module, `tool-survey "DuckLake catalog attach read write snapshot"` was run. It
found no installed skill, no library entry and no agent-native CLI that covers it — the matches were
writing skills, `iTerm2`, `joplin` and `tigris`, none of which touch a DuckLake catalog. The one
relevant installed capability, `mcp__context7`, serves documentation, not a binding, and the design
does not rest on unread documentation. So the thin module is built.

### D2 — The catalog string is configuration and never appears in a message

`catalog`, `data_path`, `dataset` and `alias` are keyword arguments. Every error the module raises
names the alias and the dataset; none interpolates `catalog`, because a Postgres catalog string
carries its password. A `duckdb.Error` raised by the engine is re-raised as the module's own
`DuckLakeError` with the alias, the dataset and the engine's message, so the string cannot reach a
log through the exception chain either.

*Alternative considered:* pass through `duckdb.Error` unchanged. Rejected: its message may echo the
attachment target on some failures, and a callback that logs an exception must not leak a
credential.

### D3 — A pinned snapshot is passed to the engine; its refusal is wrapped, not predicted

`read_ducklake_dataset` composes `AT (VERSION => n)` or `AT (TIMESTAMP => …)` from a validated
identifier and a validated instant, and lets the engine resolve it. The engine's own refusal —
`No snapshot found at version n`, `Cannot time travel to a future timestamp` — already names the
identifier and returns no rows, which is what the spec asks for. The module wraps that error in
`DuckLakeError` carrying the alias, the dataset and the engine's message.

*Alternative considered:* resolve the snapshot against `snapshots()` first, so the module owns the
refusal. Rejected on measurement: the engine's behaviour is no longer unproved, and a
pre-resolution that duplicates it would be a second authority for the same rule. It would also give
the wrong answer — `snapshots()` is catalog-wide, so it cannot say whether a given version applies
to a given dataset.

### D4 — Reads return Arrow, writes accept anything DuckDB can scan

`read_ducklake_dataset` returns a `pyarrow.Table` through `fetch_arrow_table()`. Arrow is already
the repository's tabular boundary and needs no new dependency; a caller converts to pandas or polars
with code it already has.

`write_ducklake_dataset` accepts either an object DuckDB can register (Arrow table, pandas or polars
frame) or a path/glob string read with `read_parquet`. That covers the exporter's output and an
in-process frame without the module knowing which one it got.

### D5 — The module never opens a transaction; each write is one statement

`write_ducklake_dataset` issues exactly one statement. `mode="append"` is `INSERT INTO … SELECT …
FROM <source>`; `mode="replace"` is `CREATE OR REPLACE TABLE … AS SELECT … FROM <source>`, which
also creates a dataset that does not exist yet, so the first write of a dataset needs no separate
DDL. A single statement is atomic on its own, so a write either lands whole or not at all.

The module does not begin a transaction, and this is a safety decision, not an omission: a `BEGIN`
issued while the caller already holds one aborts the caller's transaction, and the caller's later
`COMMIT` then succeeds while silently discarding everything it had staged. No DuckDB interface
reports whether a connection is in a transaction, so the module cannot check first. Staying out of
the way is the only behaviour that can never damage the caller's work.

A caller that must read and then write against a consistent state — the derived-dataset case —
opens its own transaction with `BEGIN` / `COMMIT`, calls the module's read and write inside it, and
receives the engine's refusal at `COMMIT`. The two-process test is written that way, because that is
the shape the conflict obligation is about.

*Alternative considered:* begin and commit inside the write so a caller cannot forget. Rejected by
measurement: it aborts any caller already in a transaction, and it would make a replace of several
datasets impossible to commit as one unit.

### D6 — The dependency is `duckdb`, and the catalog's version record is corrected in the same change

The extra is `duckdb = ["duckdb>=2.0.1"]`, named after its package like `delta` and `polars`, and `DEPENDENCY_DUCKDB` joins the data runtime
registry with kind `lakehouse` and capabilities `ducklake.attach`, `ducklake.write`,
`ducklake.read-snapshot`. The extension is not in it, because no package exists for it.

`ECOSYSTEM_PACKAGE_DUCKDB` records `1.5.3` while `uv.lock` already resolves `2.0.1` and the pilot
ran `2.0.1`. The catalog is the declared authority, so this change corrects it to `2.0.1`; leaving
the drift in place would make the new extra advertise a floor the lock contradicts.

`packages/di-effect-adapters/pyproject.toml` repeated the stale floor in two places — its mandatory
dependency list and its `duckdb` extra. One fact, one owner: both follow the catalog record, so
both move to `>=2.0.1` in the same change. The adapters' DuckDB backend calls only `connect`, which
2.0 keeps, and the lock already installs `2.0.1`, so nothing a consumer receives changes.

*Alternative considered:* keep `1.5.3` and let the extra say `>=1.5.3`. Rejected: DuckLake's
history format is versioned with DuckDB, and the only configuration this change has measured is
`2.0.1`. A floor nobody tested is worse than a higher one that was.

### D7 — The conflict obligation is proved by two operating-system processes

`tests/integration/di_effect_data/test_ducklake_conflict.py` spawns two `sys.executable -c` children
that both attach to one catalog and rewrite the same rows, then asserts exactly one exit code 0, one
non-zero, and the winner's values in every row. A single interpreter cannot show this: DuckDB's
transaction state is per connection, and two connections in one process would still be one
scheduler's view.

The module is also exercised in one process for everything else. Every test in the file is skipped
unless `DI_EFFECT_DUCKLAKE_CATALOG` names a reachable catalog and `DI_EFFECT_DUCKLAKE_DATA` a data
directory, so the repository's default check stays offline and does not gain a Postgres service.

Before writing it, `tool-survey "two-process concurrency acceptance test"` was run and found
nothing that runs this for us: the only matches were `wiremock`, `elevenlabs` and `cloakbrowser`.
`SUBPROCESS` of the same interpreter is the whole mechanism, so no tool is added.

## Risks / Trade-offs

- **First use needs network.** `INSTALL ducklake` fetches the extension into DuckDB's cache; an
  offline host fails at attach. → Deployment pre-seeds the cache in the image; the module reports
  the failure as `DuckLakeError` naming the alias, so the cause is one line, not a stack. The
  architecture decision already records this as a deployment constraint.
- **A catalog is a service.** Postgres is one more thing to run. → Out of scope here and owned by
  the platform change, which already runs it. This change stays usable against any reachable
  catalog, so a throwaway one in a test proves the contract.
- **The catalog's clock decides `as_of`.** Two writers on hosts with skewed clocks could order
  snapshots differently from the wall clock a backtest records. → A backtest pins the snapshot id
  it resolved and records both; `as_of` is the convenience, the id is the proof.
- **`mode="replace"` deletes rows.** A `DELETE`+`INSERT` that commits replaces the dataset's
  content; a caller that meant to append loses history. → The mode is an explicit argument with no
  default beyond `append`, and the returned snapshot id lets the caller verify what it did.
- **Version 2.0.1 is recent.** The lock's sdist was uploaded 2026-11-20, inside the repository's
  supply-age policy at the time of writing. → The floor is a range (`>=2.0.1`), not a pin, so a
  patched release resolves without a change.

## Migration Plan

Additive: one module, one export, one extra, one registry entry, one catalog correction. Nothing
existing changes shape, and an install without the extra behaves as before. Rollback is removing
the extra and the module; no data or catalog is created by this change.
