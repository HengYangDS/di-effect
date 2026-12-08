# Proposal

## Why

The lakehouse design of 2026-12-07 keeps a cold copy of each warehouse dataset in an archive lake:
plain Parquet under Hive paths, append-only, with a manifest that states what the warehouse said it
exported. Its first phase exports one dataset, the bars, every day, and checks the copy with a second
engine. The pilot of the same day proved the shape against a live DolphinDB 3.00.6, but nothing in
the repository can export a warehouse dataset, and nothing checks an archive against what the
warehouse reported. A backtest that reads the archive cannot tell a complete partition from a
half-written or damaged one.

Measured against values the pilot never held, its row encoding would have failed on real data in
three ways, each a checksum that differs while the rows agree:

- DolphinDB's `format` rounds a tie half up and DuckDB's `printf` rounds it half to even: `0.03125` at
  four decimals is `0.0313` in one and `0.0312` in the other.
- DolphinDB prints `1e20` as `1.0000E20`; DuckDB prints all twenty-one digits.
- DolphinDB's `SSSSSS` pattern pads the milliseconds instead of printing microseconds: `09:30:00.123`
  becomes `.000123`.

The pilot passed because its prices held no ties and its timestamps were whole seconds. The Python
client also returns an `INT` or `LONG` column that holds a null as a float column, so a Parquet file
written from its frame silently changes the column's type.

## What Changes

- A new storage package `di_effect_data.io.storage.archive` owns the archive lake's contract: the
  declaration of an archived dataset, its canonical encoding, the manifest, the export and the
  reconciliation.
- Encoding v1 writes every value that is not a string as an integer that both engines compute the
  same way: a double as `round(x × 10^scale)`, a timestamp as its epoch count at its own
  resolution, a date as days since the epoch. A string is prefixed with its length in bytes; a null
  is an empty field. Both renderings, for DuckDB and for DolphinDB, are derived from the one
  declaration.
- An export stages each partition, writes its Parquet with the declared schema, recomputes the
  digest over the staged file with DuckDB and compares it with the warehouse's own, and publishes
  only when they agree. The manifest is written after the partitions it names, under a writer lock.
- Reconciliation recomputes every listed partition with DuckDB, removes a partition that disagrees
  or cannot be read from the manifest, moves its files under `_quarantine/`, and reports it; the
  next export writes it again from the warehouse.
- A DolphinDB source, `di_effect_data.io.connectors.database.dolphindb.archive`, lists the
  warehouse's partitions, fetches one with the declared schema, and computes its digest on the
  server, refusing a partition whose canonical order is not a key.
- An example under `examples/data_platform/archive/` declares the bars dataset and schedules the
  export and the reconciliation as two pipelines, projected into Dagster through the existing
  adapter, with every endpoint, path and credential taken from the environment.

## Capabilities

### New Capabilities

- `archive-lake`: the archive zone's dataset contract — a digest computed by the source and checked
  by a second engine, a pinned engine-independent encoding, a key as the canonical order, nothing
  unverified made visible, idempotent and append-only re-export, only closed partitions exported,
  quarantine of a disagreeing partition, one writer per dataset, ISO dates in partition paths, and
  configuration over hard-coding.

### Modified Capabilities

None. `research-lake` owns the research zone, where research jobs are the authority; the archive is a
derived copy of the warehouse with its own obligations.

## Impact

- `packages/di-effect-data`: a new storage package and a DolphinDB connector module, one
  capability each added to the DuckDB and pyarrow entries of the runtime registry, and their tests.
- `examples/data_platform/archive/`, its catalog entry, its place in the examples' Dagster code
  location, and a guide page under `docs/guides/data-platform/`.
- Dependencies: none new. The data package gains an `archive` extra that combines its `duckdb` and
  `pyarrow` extras with `di-effect-stdlib[filelock]`, all of which the lock already resolves; the
  `services` dependency group gains that extra, so the service test can export and reconcile
  against the stack's DolphinDB.
- No public API is changed or removed.
- Out of scope: running the export daily for a week, which is the phase's acceptance and needs an
  environment the owner chooses; object storage and replication (phase 4); DolphinDB's server-side
  Parquet plugin, which the base image does not hold; a reader API for consumers; and late
  corrections in the warehouse, because reconciliation compares the archive with its manifest, not
  with the warehouse.
