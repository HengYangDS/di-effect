---
subject: di-effect:guides:data-platform:ducklake-research-zone
role: reference
state: active
relations:
  part_of: README.md
---

# Data Platform - The DuckLake Research Zone

A research dataset is a table in a DuckLake catalog: a Postgres database that records snapshots,
plus the Parquet files the table's data is written to. `di_effect_data.io.storage.ducklake` gives
six operations over it, and it keeps the catalog's connection string out of every message it
raises.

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

The catalog string may carry a password. The module redacts it from any error it raises, so
logging an exception is safe.

## The six operations

| Call                             | What it does                                                                |
| -------------------------------- | --------------------------------------------------------------------------- |
| `connect_ducklake(…)`            | Opens a connection and attaches the catalog.                                |
| `write_ducklake_dataset(…)`      | Writes the whole dataset (`mode="replace"`) or adds rows (`append`).        |
| `read_ducklake_dataset(…)`       | Reads as a PyArrow table, at the current state or a pinned snapshot.        |
| `list_ducklake_snapshots(…)`     | Lists the catalog's snapshots, oldest first.                                |
| `run_ducklake_transaction(…)`    | Runs a read-and-write in one transaction, again when a conflict refuses it. |
| `replace_ducklake_partitions(…)` | Makes the named partitions hold exactly the given rows.                     |

```python
import pyarrow as pa

ducklake.write_ducklake_dataset(connection, "factor", pa.Table.from_pylist(rows), mode="replace")

snapshots = ducklake.list_ducklake_snapshots(connection)
pinned = ducklake.read_ducklake_dataset(
    connection, "factor", snapshot=snapshots[-1].snapshot_id
)
```

`mode="replace"` creates the dataset when it does not exist, so the first write of a dataset needs
no separate DDL.

## Two behaviours that surprise callers

**An unknown snapshot is refused.** Pinning a version the catalog does not have raises
`DuckLakeError` naming the version, and returns no rows. The same holds for an instant after the
last snapshot or before the first.

**A small dataset has no files.** DuckLake inlines a small write into the catalog, so a dataset can
hold rows while its directory holds no Parquet file. Never infer a dataset's size or emptiness
from its files; read the row count through the catalog.

## Read, then write, in one transaction

DuckLake refuses a conflicting transaction at `COMMIT`, not at the statement that caused it, so a
caller that reads and then writes needs both in one transaction and a retry when the commit is
refused. `run_ducklake_transaction` owns that transaction. It calls the work with the connection,
commits, and when the commit is refused for a conflict it calls the work again from the start, so
the next attempt reads what the other writer committed:

```python
def derive(lake: object) -> int:
    current = ducklake.read_ducklake_dataset(lake, "factor")
    rows = recompute(current)
    return ducklake.replace_ducklake_partitions(
        lake, "factor", rows, column="dt", values=[day]
    )


commit = ducklake.run_ducklake_transaction(connection, derive, attempts=3)
commit.value, commit.attempts
```

The work must not commit or roll back. Any error it raises rolls the transaction back and reaches
the caller unchanged; a commit refused for another reason, or refused on every attempt, raises
`DuckLakeError`. The other operations never open a transaction, because a `BEGIN` inside one the
caller already holds aborts it, and DuckDB offers no way to ask whether a connection is in one.

Which concurrent changes conflict is DuckLake's rule, not this module's. Two transactions that both
only insert into a table both commit, so two writers that each add the same day leave it twice. A
transaction that deletes from a table that another inserted into is refused, also when its delete
matched no row. `replace_ducklake_partitions` deletes before it inserts, so of two transactions
that replace partitions of one dataset at once, only one commits; a derived dataset written that
way cannot hold a day twice. `tests/integration/di_effect_data/` and
`tests/integration/examples/test_research_factor_job.py` prove these with two operating-system
processes, because one interpreter cannot.

## A derived dataset: the daily bar factors

The [research example](../../../examples/data_platform/research/README.md) is the first job built on
these operations. Each day after the archive's reconciliation, it reads the bars archive's manifest,
checks each day it is about to use with the archive's own partition check, and derives one row per
instrument and day with DuckDB over the published files. Each row records the day's checksum and
the factor version, and a run rewrites only the days whose checksum or version changed, so raising
the version recomputes the history while the old version stays readable at an earlier snapshot.

## Limits

- Snapshots are numbered per catalog, not per dataset, and an inlined write's change record names a
  file rather than a table. Every listed version is a valid pin for any dataset that existed at it,
  but the list cannot be narrowed to one dataset.
- The `ducklake` DuckDB extension is installed and loaded by DuckDB on first attach. On a host with
  neither network nor a pre-seeded extension cache, that attach fails; the error names the alias.
- Provisioning the catalog, running the export job and landing the archive files belong to the
  platform's own changes, not to this module.

Back: [Data Platform Guide](README.md)
