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
four operations over it, and it keeps the catalog's connection string out of every message it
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

## The four operations

| Call                         | What it does                                                         |
| ---------------------------- | -------------------------------------------------------------------- |
| `connect_ducklake(…)`        | Opens a connection and attaches the catalog.                         |
| `write_ducklake_dataset(…)`  | Writes the whole dataset (`mode="replace"`) or adds rows (`append`). |
| `read_ducklake_dataset(…)`   | Reads as a PyArrow table, at the current state or a pinned snapshot. |
| `list_ducklake_snapshots(…)` | Lists the catalog's snapshots, oldest first.                         |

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

The module never opens a transaction, and that is deliberate: a `BEGIN` issued inside one the
caller already holds aborts it, and DuckDB offers no way to ask whether a connection is in one. A
caller that must read and then write against one consistent state opens its own:

```python
connection.execute("BEGIN TRANSACTION")
try:
    current = ducklake.read_ducklake_dataset(connection, "factor")
    ducklake.write_ducklake_dataset(connection, "factor", derived, mode="replace")
    connection.execute("COMMIT")
except Exception:
    connection.execute("ROLLBACK")
    raise
```

Two such transactions that meet on the same rows cannot both commit: the later one is refused at
`COMMIT` with a conflict, and the dataset keeps the winner's values. `tests/integration/di_effect_data/`
proves this with two operating-system processes, because one interpreter cannot.

## Limits

- Snapshots are numbered per catalog, not per dataset, and an inlined write's change record names a
  file rather than a table. Every listed version is a valid pin for any dataset that existed at it,
  but the list cannot be narrowed to one dataset.
- The `ducklake` DuckDB extension is installed and loaded by DuckDB on first attach. On a host with
  neither network nor a pre-seeded extension cache, that attach fails; the error names the alias.
- Provisioning the catalog, running the export job and landing the archive files belong to the
  platform's own changes, not to this module.

Back: [Data Platform Guide](README.md)
