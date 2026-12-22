# Design: Run Manifest, Cut, Pin Registry and Expiry

## Context

DR-0059 puts the execution cut and the run manifest on the lake plus an independent Postgres
registry schema of catalog PITR grade, and makes expiry required infrastructure: expiry stays off
until a pin registry, a keep-set job and their shared advisory lock exist. The pin registry
schema holds `run_id`, `catalog`, `snapshot_id`, `commit_ts`, `pin_class`, `created_at` and
`released_at`. A run pins catalog-level snapshots and releases them at its end; long
reproducibility materialises its inputs or records the file-list digest. The keep-set job takes
the lock, reads unreleased pins, runs a dry-run expiry list, diffs it with the pins, rechecks
under the lock, expires explicit versions only (never `older_than`) and writes an audit event,
exporting `(snapshot_id, snapshot_time, changes)` of expiring snapshots to a non-expiring audit
table; `changes` names every table and does not leave a restricted domain. A pinned read past
the horizon fails closed. Row-level `as_of` holds only on immutable-append tables whose row-level
columns are immutable and whose superseded versions survive compaction and rewrite; a table
written by physical UPDATE or DELETE is refused at contract compile unless declared a derived
table with no row-level `as_of` bounded by the reproducibility horizon.

The repository has `di_effect_data.io.storage.ducklake` (connect, read at `snapshot` or `as_of`,
list snapshots, write, replace partitions, run a transaction) and the lakehouse writers under
`di_effect_data.io.storage.lakehouse`, which share the write discipline (inlining off, long global
expiry). It has the dataset contract validator in `di_effect_data.contract.dataset` and the
as-of-k claims view in `di_effect_data.cdc.state.claims`. It has no cut vector, no run manifest,
no pin registry, no keep-set job, no fail-closed pinned read and no T3 baseline. This Change
implements DR-0059's Change-sequence step 4. It cites `DR-0059` and `DR-0060`.

## Goals / Non-Goals

**Goals.**

- Record one run's cut and identity as an immutable `RunManifest`; require a recorded cut to equal
  it item by item; digest a snapshot's file list as the table digest.
- Hold a pin registry schema, register a run's catalog-level snapshot pins and release them,
  both under one shared advisory lock.
- Run the keep-set job that expires explicit unpinned snapshot versions, rechecks pins under the
  lock, writes and exports its audit rows, and never calls `older_than`.
- Read a `(catalog, snapshot_id)` pin vector fail-closed: refuse a missing cross-catalog pin, an
  absent or expired snapshot and a read past the reproducibility horizon; keep row-level `as_of`
  answering on an immutable-append table after expiry.
- Refuse at contract compile a physical UPDATE or DELETE table with a row-level `as_of` read
  unless it is a derived table with no row-level `as_of` and a declared reproducibility horizon.
- Record the T3 snapshot-scale baseline.

**Non-Goals.**

- Deploying the registry schema to a Postgres server, running a scheduled keep-set job in
  Kubernetes, implementing an orchestrator's cut record, or splitting to a second catalog.
- Changing the DuckLake adapter's read, write or snapshot-listing operations.
- Compliance deletion itself; only the tombstone rule is stated.

## Architecture

### Semantic owners

| Behaviour                                                        | Owner                                               |
| ---------------------------------------------------------------- | --------------------------------------------------- |
| Cut vector, run manifest, file-list digest, recorded-cut check   | `io/storage/lakehouse/run_manifest.py`              |
| Pin registry schema, advisory lock, register, release, pins read | `io/storage/lakehouse/pins.py`                      |
| Keep-set dry run, diff, recheck, explicit expiry, audit export   | `io/storage/lakehouse/keep_set.py`                  |
| Row-level `as_of` refusal at contract compile                    | `contract/dataset.py` (`validate_dataset_contract`) |
| Pinned read at one snapshot                                      | `io/storage/ducklake.py` (`read_ducklake_dataset`)  |

### 1. Cut vector and run manifest

`CutEntry(catalog, snapshot_id, commit_ts)` is one catalog's pin: a plain catalog name, a
non-negative snapshot id and a timezone-aware commit time. `Cut(entries)` holds at least one entry
and names each catalog once. `table_digest(files)` takes the rows of the snapshot's file list
`(path, size, row_count)`, checks them, sorts them by path and returns the SHA-256 of the
`path\tsize\trow_count` lines joined by newlines; the order given never changes the digest and any
field change does. A `TableDigest` pairs `(catalog, table)` with a lowercase 64-hex digest.

`RunManifest` is frozen and holds `run_id`, `cut`, `knowledge_cutoff`, `rules_as_of`,
`contract_version`, `read_mode` (the closed set from `contract.dataset.READ_MODES`),
`table_digests` (at least one, one per catalog and table), `subject`, `actor`, `policy_version`
and `approval_id`. Every text field is non-empty and every time is timezone-aware. The same
`LakeError` the lakehouse uses reports a mismatch; `ValueError` refuses an invalid input.

`require_recorded_cut(cut, recorded)` compares the orchestrator's recorded cut, a sequence of
`(catalog, snapshot_id, commit_ts)` records, with the manifest item by item: a missing catalog,
an extra catalog, a differing snapshot id or a differing commit time raises `LakeError` naming
the difference. The cut itself is the single authority; the recorded form is only checked.

### 2. Pin registry and shared advisory lock

`PIN_REGISTRY_SCHEMA` (`lake_pin_registry`) and `REGISTRY_DDL` create the schema and its `pin`
table with the seven record columns, a primary key on `(run_id, catalog)` and a `pin_class` check
over `PIN_CLASSES` (`run`, `reproducibility`). The schema is meant to live in its own Postgres
database or schema at the catalog's PITR grade; the module only declares and uses it through a
DB-API connection the caller supplies, and the caller commits.

`REGISTRY_LOCK_KEY` is one constant 64-bit key. `acquire_lock` runs
`SELECT pg_advisory_xact_lock(%s)`: the lock is transaction-scoped and released when the caller
commits or rolls back the registry transaction, so it spans the rows the transaction makes
visible. `register_pins`, `release_pins` and `run_keep_set` each take it, and `ensure_registry`
runs inside the locked section.

`register_pins(connection, manifest, *, pin_class, created_at)` inserts one row per cut entry
with `released_at` null. `release_pins(connection, run_id, *, released_at)` sets `released_at`
for that run's unreleased rows only. `unreleased_pins(connection)` returns the `PinRow` records
whose `released_at` is null.

### 3. Keep-set job

`run_keep_set(lake_connection, registry_connection, *, catalog, alias, now, older_than, actor)`
runs in one sequence:

1. take the shared transaction-scoped lock on the registry connection and create the registry
   when absent;
2. read the unreleased pins for `catalog`;
3. list the lake catalog's snapshots and compute the dry-run expiry candidates: snapshots whose
   `snapshot_time` is older than `now - older_than`, excluding the newest snapshot, which
   DuckLake never expires;
4. diff the candidates against the pins by snapshot id, so a pinned snapshot is kept;
5. recheck the unreleased pins under the lock and diff again, so a pin registered between the
   first read and the expiry is honoured;
6. expire the remaining candidates by explicit version: one
   `CALL ducklake_expire_snapshots('<alias>', versions => [...])`, never with `older_than`;
7. re-list the catalog's snapshots and keep the ids that are actually gone;
8. append one audit row per gone snapshot to the non-expiring audit table
   `{alias}.main.lake_expiry_audit` with `(snapshot_id, snapshot_time, changes, expired_at,
actor)`; `changes` is the snapshot's record with each DuckLake table id replaced by its
   `schema.table` name from the catalog metadata tables `ducklake_table` and `ducklake_schema`,
   so every changed table is named.

`KeepSetResult(candidates, kept, expired)` holds the dry-run candidate ids, the candidate ids
still present (pinned or retained), and the ids that are gone. Nothing is expired when the
candidate list is empty and no expiry call is made; the caller's commit releases the lock.

### 4. Fail-closed pinned read

`PinnedRead(catalog, dataset, alias)` names one table to read in one catalog. `read_pinned(
connection, reads, *, cut, pins, now, reproducibility_horizon)` takes `pins` from the caller's
`unreleased_pins(...)` read and first checks the vector: every cut catalog must have a pin in
`pins` with the same snapshot id, and every read must name a catalog in the cut; a missing pin
for any catalog in the vector raises `LakeError` before a read runs. Each cut entry's `commit_ts` must be within
`reproducibility_horizon` of `now`, else the read fails closed. For each read the snapshot must
still exist in the catalog — the pinned read lists the catalog's snapshots and refuses when the
pinned id is absent — and then calls `read_ducklake_dataset(connection, dataset,
snapshot=snapshot_id, alias=alias)`. `require_pins` and `require_horizon` are the pure checks,
so the same rules hold without a connection.

Row-level `as_of` stays on the claims view: a table written by appending versions (including a
closing version with a new `known_from`) does not depend on snapshot retention, so
`as_of_view(claims, as_of=k)` still answers at a cutoff in the horizon after the keep-set has
expired the catalog's older snapshots. DR-0059 states the compaction/rewrite invariant (the
row-level `as_of` result for every cutoff in the horizon is identical row by row before and
after compaction or rewrite); this Change states it as the precondition that `mutation: append`
declares and does not run a compaction or rewrite drill.

### 5. Row-level `as_of` precondition in the contract

`validate_dataset_contract` gains a `mutation` check. A contract may declare `mutation`
(`append` by default, or `physical_update_delete`) and `derived` (false by default). A
`physical_update_delete` contract with a row-level `as_of` read is refused unless it declares
`derived: true`, declares no row-level `as_of` read, and gives `retention.reproducibility_horizon`
as non-empty text; an unknown `mutation` is reported. An `append` contract, including a state
zipper that appends a closing version with a new `known_from`, keeps its row-level `as_of` read
and validates.

### 6. T3 baseline

The T3 snapshot-scale baseline is arithmetic over the record's figures and one measured run on
this host: 200 datasets committing once a minute is 200 × 60 × 24 = 288,000 snapshots a day, and
1,000,000 snapshots arrive in 3.47 days. The guide records the baseline next to the measured
commit time at 3,650 and 10,000 snapshots from the revision record and this host's median of 7.44,
7.50 and 8.29 ms per commit at 500, 1,000 and 2,000 snapshots (SQLite catalog, one `INSERT` per
snapshot, 2026-12-22). The measurement script and result live in the ignored local evidence
directory, not in the package.

## Decisions

- **Put the pin registry in its own Postgres schema.** DR-0059 puts it at catalog PITR grade,
  outside the DuckLake catalog's own expiry; storing it inside the lake catalog would let the
  lake's expiry touch the registry.
- **Expire explicit versions only, never with `older_than`.** The keep-set job pins its diff
  before it expires, so a snapshot pinned from a listing cannot be overtaken by a time window;
  `versions => [...]` names exactly the ids that were unpinned under the lock.
- **A missing pin fails the read.** A pinned read raises rather than returning an empty result or
  reading the current state, so a missing cross-catalog pin or an expired snapshot is never a
  silent partial read.
- **Check row-level `as_of` in the contract, not in the lake writers.** The contract is the one
  place a dataset declares its read modes and mutation; a lake writer only sees a table name and
  cannot know whether the run needs row-level history.
- **Resolve changed table ids through the catalog metadata tables.** DuckLake's snapshot `changes`
  record carries table ids for most changes, so the audit export maps them through `ducklake_table`
  and `ducklake_schema` in the attached metadata database instead of storing ids that name no
  table.
- **Report the T3 baseline from arithmetic plus a loopback measurement.** The snapshot count is a
  scale trigger for the second horizon and the second catalog split; a single-host loopback run
  states mechanism and order of magnitude, not a production capacity.

## Risks / Trade-offs

- **The registry is exercised through a DB-API boundary and SQL.text checks, not a live
  Postgres.** The unit tests assert the statements and the lock calls; a live Postgres run is
  left to deployment.
- **The audit table naming reads the metadata database attached as `__ducklake_metadata_<alias>`.**
  It was verified with DuckDB 2.0.1 and a SQLite catalog; another catalog type or DuckLake version
  could name that attachment differently.
- **The transaction-scoped lock depends on the caller committing the registry transaction.** A
  caller that holds the transaction open holds the lock; a caller that returns without committing
  releases it without its rows being visible.
- **The keep-set lists snapshots before expiring.** A snapshot committed between the listing
  and the expiry call is not in the explicit version list and is never expired by this run.
- **The audit table lives in the lake catalog's `main` schema.** It is one more table that
  changes flow through; a snapshot expiry never expires rows of a table, only old catalog
  snapshots, so the audit rows stay.
- **A physical UPDATE or DELETE table that omits `mutation` is treated as append.** The contract
  schema has no earlier field for mutation; a table that mutates physically and declares a
  row-level `as_of` read must say so, and the guide states the rule.
- **T3 is a baseline, not a production measurement.** The arithmetic is exact; the per-snapshot
  commit time comes from the revision record's loopback run and this host's evidence.

## Change sequence

| Step | Change                                | Lands                                                              |
| ---- | ------------------------------------- | ------------------------------------------------------------------ |
| 4    | `run-manifest-cut-pin-expiry` (this)  | Cut, manifest, pin registry, keep-set, pinned read, contract check |
| 5    | Orchestration and resource projection | IR declarations, adapters, orchestrator proof, Kubernetes shell    |
