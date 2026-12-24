---
subject: di-effect:guides:data-platform:ducklake-research-zone
role: reference
state: canonical
relations:
  part_of: README.md
---

# Data Platform - The DuckLake Lake and Research Zone

A DuckLake catalog records snapshots over Parquet files. The lake holds three policy namespaces:
`raw` for raw ODS landing and claims, `curated` for exported history and compared values in the
facts zone, and `research` for research-derived data. A namespace is neither an authorization nor a
retention boundary; the catalog is. `di_effect_data.io.storage.ducklake` gives six operations over
the adapter and keeps the catalog's connection string out of every message it raises;
`di_effect_data.io.storage.lakehouse` declares lake tables and holds the one writer of each table.

## Configuration

Nothing is compiled in. The catalog connection string, the data directory and the catalog's alias
are arguments:

```python
import di_effect_data.io.storage.ducklake as ducklake

connection = ducklake.connect_ducklake(
    catalog="ducklake:postgres:dbname=research host=db.internal port=5432 user=lake password=…",
    data_path="s3://research-lake/ducklake",
    alias="lake",
)
```

The catalog string may carry a password. The module redacts it from any error it raises, so logging
an exception is safe.

## The six operations

| Call                             | What it does                                                                |
| -------------------------------- | --------------------------------------------------------------------------- |
| `connect_ducklake(…)`            | Opens a connection and attaches the catalog.                                |
| `write_ducklake_dataset(…)`      | Writes the whole dataset (`mode="replace"`) or adds rows (`append`).        |
| `read_ducklake_dataset(…)`       | Reads as a PyArrow table, at the current state or a pinned snapshot.        |
| `list_ducklake_snapshots(…)`     | Lists the catalog's snapshots, oldest first.                                |
| `run_ducklake_transaction(…)`    | Runs a read-and-write in one transaction, again when a conflict refuses it. |
| `replace_ducklake_partitions(…)` | Makes the named partitions hold exactly the given rows.                     |

Each operation's dataset argument is a plain table name in the catalog's `main` schema, or a
qualified `namespace.table` of two plain identifiers. A replace-mode write creates the namespace
schema and the table when absent. The adapter holds no namespace policy: the lakehouse writers do.

```python
import pyarrow as pa

ducklake.write_ducklake_dataset(
    connection, "research.factor", pa.Table.from_pylist(rows), mode="replace"
)

snapshots = ducklake.list_ducklake_snapshots(connection)
pinned = ducklake.read_ducklake_dataset(
    connection, "research.factor", snapshot=snapshots[-1].snapshot_id
)
```

## Declaring a lake table

A lake table is declared once as a `LakeDataset`: its name, namespace, partition column, columns
and their kinds, order, watermark and exchange-local time zone.

```python
from di_effect_data.io.storage.lakehouse.dataset import LakeColumn, LakeDataset

BARS = LakeDataset(
    name="bars",
    namespace="curated",
    partition_column="dt",
    columns=(
        LakeColumn("instrument", "string"),
        LakeColumn("ts", "timestamp", unit="ms"),
        LakeColumn("close", "double", scale=4),
        LakeColumn("volume", "integer"),
        LakeColumn("dt", "date"),
    ),
    order=("instrument", "ts"),
    watermark="ts",
    time_zone="Asia/Shanghai",
)
```

The namespace must be one of `raw`, `curated` or `research`, and the table's `qualified` name is
`namespace.name`. A naive timestamp from the source is read in the declared exchange-local time
zone; the lake stores instants as `TIMESTAMP WITH TIME ZONE`.

## One writer per table

| Namespace  | Writer                                                               | What it does                                                                                                                                                                                                                                                                                                                                                                                             |
| ---------- | -------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `curated`  | `export_lake(connection, dataset, source, *, through, …)`            | Pulls closed days from a warehouse source (`LakeSource`, such as `DolphinDbLakeSource`) into `curated.<name>`, one transaction per day. Each published day appends a revision to `lake_export_manifest` carrying its row count, high-water mark and fingerprint. A day whose source stamp equals its latest revision writes nothing; a day whose exported rows the source changed or removed is refused. |
| `raw`      | `land_raw_ods(connection, dataset, data, *, day, fingerprint, …)`    | Replaces one day's partition with a source object's rows in one transaction and appends a `lake_raw_manifest` revision carrying the row count and the object's fingerprint. A repeated fingerprint writes nothing; rows outside the day, no rows, or an empty fingerprint are refused.                                                                                                                   |
| `research` | `replace_research_partitions(connection, dataset, data, *, days, …)` | Replaces the named days (delete, then append), creating the table in the `research` schema when absent; call it inside the transaction that read what it writes.                                                                                                                                                                                                                                         |
| `raw`      | `append_claims(connection, table, claims, …)`                        | Appends one dataset's vendor, derived and correction claims to its claims table, each once under its id. [Publish a compare's verdicts](#publish-a-compares-verdicts) describes it.                                                                                                                                                                                                                      |
| `curated`  | the `write` given to `publish_verdicts(connection, result, …)`       | Appends the values that a compare admits, in the commit of their verdicts.                                                                                                                                                                                                                                                                                                                               |

The exporter, the raw landing and the partition replacement refuse a declaration in another
namespace before they read or write the catalog. Their first write creates the namespace schema and
the table, partitioned by the declared day column. A claims table is created by
`ensure_claims_table`, which refuses one outside `raw`, and a table of compared values by its
caller. Both manifest tables stay in the catalog's `main` schema, and their `dataset` column records
the qualified name.

Before a writer commits, and when a claims table or the verdict log is created,
`apply_write_discipline` sets the catalog's options: row inlining is off so exported rows are always
written as data files, and expiry is a long global interval (3650 days by default), because DuckLake
has no per-table expiry. An option that already holds its value is not
set again, so a catalog that carries the discipline is not written to.

Partitions are stamped with lake encoding v1 (`lakehouse.encoding`): the row count, the maximum of
the watermark column and the MD5 of the encoded rows in declared order. The exporter and the raw
landing verify that the written partition stamps as the source rows before recording the revision.

## Two behaviours that surprise callers

**An unknown snapshot is refused.** Pinning a version the catalog does not have raises
`DuckLakeError` naming the version, and returns no rows. The same holds for an instant after the
last snapshot or before the first.

**A small dataset has no files.** DuckLake inlines a small write into the catalog, so a dataset
written outside the lakehouse write discipline can hold rows while its directory holds no Parquet
file. Never infer a dataset's size or emptiness from its files; read the row count through the
catalog.

## Read, then write, in one transaction

DuckLake refuses a conflicting transaction at `COMMIT`, not at the statement that caused it, so a
caller that reads and then writes needs both in one transaction and a retry when the commit is
refused. `run_ducklake_transaction` owns that transaction. It calls the work with the connection,
commits, and when the commit is refused for a conflict it calls the work again from the start, so
the next attempt reads what the other writer committed:

```python
def derive(lake: object) -> int:
    current = ducklake.read_ducklake_dataset(lake, "research.factor")
    rows = recompute(current)
    return ducklake.replace_ducklake_partitions(
        lake, "research.factor", rows, column="dt", values=[day]
    )


commit = ducklake.run_ducklake_transaction(connection, derive, attempts=3)
commit.value, commit.attempts
```

The work must not commit or roll back. Any error it raises rolls the transaction back and reaches
the caller unchanged; a commit refused for another reason, or refused on every attempt, raises
`DuckLakeError`. The other operations never open a transaction, because a `BEGIN` inside one the
caller already holds aborts it, and DuckDB offers no way to ask whether a connection is in one.

Which concurrent changes conflict is DuckLake's rule, not this module's. Two transactions that both
only insert into a table both commit. A transaction that deletes from a table another inserted into
is refused, also when its delete matched no row. The raw landing replaces a day by deleting before
it inserts, and the research writer does the same, so of two transactions that replace the same
partition at once only one commits and the retried one reads what the other recorded.
`tests/integration/di_effect_data/` and `tests/integration/examples/test_research_factor_job.py`
prove these with two operating-system processes, because one interpreter cannot.

## Check, then write: lock the write to the check's snapshot

A check often reads one table and writes its result to another. DuckLake sees no conflict when the
first table changes in between, so the result commits although it is out of date. `run_checked_write` in `di_effect_data.io.storage.lakehouse.checked_write`
refuses that write. Read every input at one snapshot, decide, then write under the lock:

```python
from di_effect_data.io.storage.lakehouse.checked_write import run_checked_write

snapshot = ducklake.list_ducklake_snapshots(connection)[-1].snapshot_id
bars = ducklake.read_ducklake_dataset(connection, "curated.bars", snapshot=snapshot)
findings = inspect(bars)

run_checked_write(
    connection,
    lambda lake: ducklake.write_ducklake_dataset(lake, "research.findings", findings, mode="append"),
    tables=["curated.bars"],
    snapshot=snapshot,
)
```

`inspect` stands for the caller's own check. Name every table the decision rests on. The write
compares them with the snapshot inside its own
transaction and commits as the very next snapshot, or not at all:

- A named table with an inserted, deleted or updated row, or any table definition in the catalog
  that changed, raises `StaleCheckError`. Nothing is written and nothing is retried: read at a new
  snapshot and decide again. A snapshot that has expired since the check is answered the same way.
  A `mode="replace"` write of any table changes a definition; replacing partitions does not.
- A commit of rows to any other table costs an attempt. The write waits a little longer each time,
  compares and runs again, up to ten attempts by default, and then raises `DuckLakeError`. Prepare
  the rows before the call, so that the write is short.
- Merging or flushing files is not a change.

The connection must hold no open transaction. During the write its own `ducklake_max_retry_count`
is 0, and it is put back afterwards; other connections are not affected. The lock covers one
catalog.

## Publish a compare's verdicts

`di_effect_data.io.storage.lakehouse.verdicts` keeps the verdicts of
[`compare_sources`](domain-and-contract.md#two-source-compare-and-the-gate) in two append-only
tables of the catalog's `main` schema: `lake_verdicts`, one row for each key and publication, and
`lake_compare_evidence`, one row for each published compare. `lakehouse.claims` keeps one dataset's
claims, the compare's input, in a table of its own in `raw`. Create the tables once, before any
check:

```python
from di_effect_data.contract.compare import compare_sources
from di_effect_data.io.storage.lakehouse import claims, verdicts

claims.ensure_claims_table(connection, "raw.bar_claims")
verdicts.ensure_verdict_log(connection)
claims.append_claims(connection, "raw.bar_claims", vendor_claims)

snapshot = ducklake.list_ducklake_snapshots(connection)[-1].snapshot_id
pks = claims.claim_keys(connection, "raw.bar_claims", snapshot=snapshot)
given = claims.read_claims(connection, "raw.bar_claims", pks, snapshot=snapshot)
previous = verdicts.last_verdicts(connection, contract["id"], pks, as_of=k, snapshot=snapshot)
result = compare_sources(
    contract, given, left="vendor_a", right="vendor_b", as_of=k, previous_verdicts=previous
)
if result.gate == "pass":
    verdicts.publish_verdicts(
        connection, result, tables=["raw.bar_claims"], snapshot=snapshot, write=write_bars
    )
```

`vendor_claims` are rows as `build_claim` and `build_correction` return them, and `write_bars` is
the caller's own function that writes the admitted values through the connection it is given.

Give each dataset its own claims table, because a publication is refused when a table that its
compare read has changed. `append_claims` stores a claim once under its id: one that arrives again
is skipped and keeps its first times, and a stored id with other content raises `LakeError`. A
claim's `known_from` is when the platform publishes it, so give new claims the present time.

A compare may take some of the keys, such as one day's. `read_claims` returns every claim of the
keys it is given, corrections included, and the revocations of those claims, which may stand under
another key. A correction whose idempotency key is used again under a key that was not read is not
noticed.

Read every input at the same snapshot, and name every table one was read from: pending corrections,
falsifications and coverage count as the claims do. The cutoff `k` is UTC. The publication appends
the verdicts and their evidence row in one commit that rests on those tables, as the section above
describes, and checks each key against the log:

- The verdict must be later than the key's last published one and supersede exactly it. A compare
  that was not given the last verdict, or that a publication for an earlier cutoff overtook, raises
  `StaleCheckError`: read and compare again.
- The same compare published again appends nothing and returns zero, so a caller that lost the
  answer can run the same steps again.
- A blocked compare, a replay under an earlier `rules_as_of`, a cutoff in the future, a cutoff at or
  before the last published one, and a stored verdict id with other content raise `LakeError`.

Another dataset's publication costs an attempt and no more. `last_verdicts` returns each key's
verdict with the latest knowledge time up to a cutoff. A verdict for that cutoff may still be
published later, so a backtest passes `snapshot` to read what the log held at its own time.

`write` runs after the verdicts are appended and before the commit, so a value and its verdict are
stored together or not at all. It does not run when the verdicts were already published. The
[compare example](../../../examples/data_platform/compare/README.md) is a daily job built this way.

The log does not hold blocked compares, differences or the published values. A pass whose keys are
all masked has no verdict and stores nothing. A release is stored as its id inside the evidence
detail.

## A derived dataset: the daily bar factors

The [lakehouse example](../../../examples/data_platform/lakehouse/README.md) exports closed days of
DolphinDB bars into `curated.bars` every night, after the exchange has closed the day. The
[research example](../../../examples/data_platform/research/README.md) runs after it. It reads the
export manifest's latest revision per listed day of `curated.bars`; before deriving a chosen day it
computes that day's lake partition stamp and compares it with the revision's stamp (rows, high-water
mark and fingerprint), and a mismatch fails the run naming the day before anything is written. It
derives one row per instrument and day with DuckDB over `curated.bars` itself and replaces the
chosen days in `research.bar_factors_daily` through `replace_research_partitions`. Each row records
its input pin vector in `source_catalog` and `source_snapshot` (the catalog alias the run read and
the catalog snapshot it read at), the day's `source_digest` and `factor_version`. A run rewrites
only the days whose recorded digest or version differs from the manifest's latest fingerprint for
the day and the job's version, so raising the version recomputes the history while the old version
stays readable at an earlier snapshot. An advanced snapshot alone, from the job's own commit or
another table's, recomputes nothing. The job groups the days it writes into batches whose manifest
bars fit `BATCH_BARS` (20 million bars; a day larger than that runs alone) and commits each batch
in its own transaction, so the memory of one transaction is bounded by one batch.

## Retiring exported warehouse partitions

`retirable_partitions(connection, dataset, through=..., held=..., alias=...)` in
`di_effect_data.io.storage.lakehouse.retirement` decides which partitions a warehouse may drop
after their export. `through` is the last day past the service window; `held` maps every
partition the warehouse still holds to its current `PartitionStamp`. A day is retirable only when
it is on or before `through`, the export manifest holds a revision for it, its warehouse stamp
equals the latest revision's stamp, and the lake rows still stamp as that revision. Every other
day is held with one of `in_window`, `not_exported`, `source_changed` or `lake_mismatch`; a day
after `through` is held as `in_window` whatever the manifest says, and the manifest is read only
once a held partition is past the window, so a catalog without the manifest raises `LakeError`
only then. The decision deletes nothing and reads no warehouse.

`retire_exported_partitions(connection, dataset, warehouse, through=..., alias=...)` takes the
decision and drops the days it marks retirable. It lists the days the warehouse holds, stamps
each day's rows with `source_day_stamp` (the export's lake encoding), and passes the stamps to
`retirable_partitions`. Each deletable day is stamped again just before its drop; a day whose
rows changed in between is held as `source_changed` and kept. `DolphinDbLakeSource.drop_day`
deletes the day's rows, counts the day's rows again, and refuses a day that still holds rows. The
returned `deletable` days are the days dropped.

## The archive lake

The archive lake is frozen read-only and is not registered in this catalog; its files are reconciled
in place. See [Archive Lake](archive-lake.md).

## Limits

- Namespaces do not enforce authorization or retention; grants and deletion belong to the catalog.
- Snapshots are numbered per catalog, not per dataset, and an inlined write's change record names a
  file rather than a table. Every listed version is a valid pin for any dataset that existed at it,
  but the list cannot be narrowed to one dataset.
- Expiry is a single catalog-wide option; DuckLake 1.1 has no per-table expiry.
- The `ducklake` DuckDB extension is installed and loaded by DuckDB on first attach. On a host with
  neither network nor a pre-seeded extension cache, that attach fails; the error names the alias.
- Existing `main`-schema tables from earlier lakehouse runs are not migrated; a caller migrating
  one starts a `curated` table.
- Provisioning the catalog, the warehouse connection and the schedules belongs to the platform's
  own changes, not to these modules.

Back: [Data Platform Guide](README.md)
