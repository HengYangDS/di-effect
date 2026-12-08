---
subject: di-effect:guides:data-platform:archive-lake
role: reference
state: active
relations:
  part_of: README.md
---

# Data Platform - The Archive Lake

The archive lake keeps a cold copy of warehouse datasets as plain Parquet. Each dataset is exported
once a day and checked by a second engine, so a backtest that reads it can tell a verified partition
from a half-written or damaged one. `di_effect_data.io.storage.archive` owns the contract, and
`di_effect_data.io.connectors.database.dolphindb.archive` reads from DolphinDB.

## Layout

```text
<root>/<dataset>/<partition column>=<yyyy-MM-dd>/part-0.parquet
<root>/<dataset>/_manifest.json     the partitions a reader may trust, written last
<root>/<dataset>/_quarantine/       partitions reconciliation took out, each with finding.json
<root>/<dataset>/_writer.lock       held by the one export or reconciliation running
```

The files hold the declared columns; the partition column is carried by the path, so a reader with
Hive partitioning types it as a date and prunes by it.

**A reader trusts a partition only when the manifest lists it.** A directory the manifest does not
name is mid-write or left by a crash, and is ignored. The manifest also records each partition's row
count, watermark and checksum, so a reader can prove what it read.

## Declaring a dataset

```python
from di_effect_data.io.storage.archive.dataset import ArchiveColumn, ArchiveDataset

BARS = ArchiveDataset(
    name="bars",
    partition_column="dt",
    columns=(
        ArchiveColumn("instrument", "string"),
        ArchiveColumn("ts", "timestamp", unit="ms"),
        ArchiveColumn("close", "double", scale=4),
        ArchiveColumn("volume", "integer"),
    ),
    order=("instrument", "ts"),
    watermark="ts",
)
```

`order` must identify each row of a day: an export refuses a day in which two rows share it or one
holds a null. A `double` declares the decimals its checksum keeps, and a `timestamp` its unit. The
DolphinDB source compares the declaration with the table's column types and refuses a mismatch by
naming the column. A changed declaration is a new dataset: the export refuses a manifest written for
another one.

## The two operations

| Call                                               | What it does                                                                                          |
| -------------------------------------------------- | ----------------------------------------------------------------------------------------------------- |
| `export_archive(dataset, source, root, through=…)` | Exports every closed day up to `through` that the manifest does not list; `days=` names them instead. |
| `reconcile_archive(dataset, root)`                 | Recomputes every listed partition with DuckDB and quarantines each that disagrees.                    |

```python
from datetime import date

from di_effect_adapters.database.dolphindb.sessions.wrapper import DolphinDbSession
from di_effect_data.io.connectors.database.dolphindb.archive import DolphinDbArchiveSource
from di_effect_data.io.storage.archive.export import export_archive
from di_effect_data.io.storage.archive.reconcile import reconcile_archive

session = DolphinDbSession("warehouse:8848", user=user, password=password)
source = DolphinDbArchiveSource(session, database="dfs://market", table="bars")
export_archive(BARS, source, "/data/archive", through=date(2026, 1, 5))
report = reconcile_archive(BARS, "/data/archive")
assert report.clean, report.findings
```

An export stages every chosen day, writes its file with the declared schema, recomputes the digest
over the file with DuckDB, and publishes only when it equals the digest DolphinDB computed on the
server. If any day fails, nothing is published. A published day is never rewritten: exporting it
again does nothing when the warehouse still agrees, and is refused when the warehouse changed it.

Reconciliation removes a disagreeing partition from the manifest first, then moves its files to
`_quarantine/`. The next export writes that day again from the warehouse, so a corruption is caught,
reported, and repaired without an operator.

The [archive example](../../../examples/data_platform/archive/README.md) schedules both operations in
Dagster and lists the settings it reads from the environment.

Install the `archive` extra of `di-effect-data`. The DolphinDB source also needs the `dolphindb`
extra of `di-effect-adapters`.

## The checksum

Both engines encode each row the same way and hash the rows in the declared order, so the two
checksums agree only when the rows do. Every value that is not a string is written as an integer
both engines compute alike: a double as `round(x × 10^scale)`, a timestamp as its count of units
since the epoch, a date as days since 1970-01-01. A string is prefixed with its length in bytes.
Fixed-scale text is not used, because the two engines round ties and format large numbers
differently.

## Recovery

| What happened                         | What the archive does                             | What to do                                  |
| ------------------------------------- | ------------------------------------------------- | ------------------------------------------- |
| An export failed                      | Nothing was published; the manifest is unchanged. | Run it again.                               |
| A partition was damaged               | Reconciliation quarantined it and failed its run. | Nothing: the next export writes it again.   |
| The warehouse changed a published day | The export refuses the day.                       | Decide the correction; it is not automatic. |
| A day's order is not a key            | The export refuses the day.                       | Fix the duplicate rows in the warehouse.    |
| The warehouse is down                 | The archive stays readable up to its watermarks.  | Run the export when the warehouse is back.  |

## Limits

- The archive root is a POSIX filesystem. Object storage and replication need a lock and a
  manifest-then-files check of their own.
- Each digest builds one string per partition in both engines. A day of minute bars is well within
  that; a much larger partition should be split finer.
- A double that is NaN, infinite, or too large for an integer at its scale cannot be encoded. The
  staged verification fails and the export refuses the day.
- Reconciliation compares the archive with its manifest, not with the warehouse.

Back: [Data Platform Guide](README.md)
