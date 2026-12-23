---
subject: di-effect:guides:data-platform:archive-lake
role: reference
state: canonical
relations:
  part_of: README.md
---

# Data Platform - The Frozen Archive Lake

The archive lake keeps a cold copy of warehouse datasets as plain Parquet. It is frozen read-only:
it accepts no new export. Its storage package declares datasets, reads manifests, encodes rows,
reconciles the archive and verifies a handover, and holds no operation that writes a partition or
a manifest. New history
goes to the lake's `curated` namespace through the lakehouse export described in the
[DuckLake Research Zone](ducklake-research-zone.md) guide. `di_effect_data.io.storage.archive` owns
the contract.

## Layout

```text
<root>/<dataset>/<partition column>=<yyyy-MM-dd>/part-0.parquet
<root>/<dataset>/_manifest.json     the partitions a reader may trust
```

The files hold the declared columns; the partition column is carried by the path, so a reader with
Hive partitioning types it as a date and prunes by it.

**A reader trusts a partition only when the manifest lists it.** A directory the manifest does not
name is ignored. The manifest also records the encoding version, the column kinds, and each
partition's row count, watermark and checksum, so a reader can prove what it read.

An archive root left with `_writer.lock` or `_quarantine` entries from earlier exports is read as it
is: reconciliation ignores them, and the owner may delete them.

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

`order` must identify each row of a day. A `double` declares the decimals its checksum keeps, and a
`timestamp` its unit. A changed declaration is a new dataset: reconciliation refuses a manifest
written for another one by naming the dataset.

## Reconciliation

| Call                               | What it does                                                                                                                |
| ---------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| `reconcile_archive(dataset, root)` | Recomputes every listed partition with DuckDB and compares it and the listed files with the manifest; reports each finding. |

```python
from di_effect_data.io.storage.archive.reconcile import reconcile_archive

report = reconcile_archive(BARS, "/data/archive")
assert report.clean, report.findings
```

For each partition the manifest lists, reconciliation reads the listed files, computes the row
count, watermark and checksum with DuckDB, an engine other than the one that wrote them, and
reports any file that is missing, unreadable or different. It refuses an archive that has no
manifest.

Reconciliation is read-only: it takes no lock, rewrites no manifest, moves or deletes no file, and
creates no directory. A root the caller can only read reconciles, and a disagreeing partition stays
listed and in place; the archive reads as unclean.

The [archive example](../../../examples/data_platform/archive/README.md) schedules reconciliation in
Dagster and lists the settings it reads from the environment. Reconciliation reads Parquet through
DuckDB; the archive's own Parquet encoding needs the `archive` extra of `di-effect-data`.

## Retirement

The archive retires when its last dataset is migrated to the lake and reconciled. Check a dataset's
handover before retiring it:

```python
from di_effect_data.io.storage.archive.handover import verify_handover

report = verify_handover(BARS, "/data/archive", migrated_days=migrated)
assert report.retirable, (
    report.reconciliation.findings,
    report.files_unchanged,
    report.unexpected,
    report.unmigrated,
)
```

`verify_handover` runs reconciliation and reports the dataset retirable only when reconciliation is
clean, every listed file and the manifest kept their inode and SHA-256 across the check, the
caller names every listed day as migrated to the lake and reconciled, and the dataset directory
holds only the manifest, the listed partitions and files, and the directories leading to a listed
file. It writes nothing and works on a read-only root. A finding, a missing file, a file or manifest changed during the check, an
unexpected entry (old export residue such as `_writer.lock` or `_staging`, an unlisted partition
directory, a symlink, or a file a listing does not name) or an unmigrated listed day keeps the dataset from
retiring, and the report names each one. It raises `ArchiveError` for an archive with no manifest
or one written for another declaration.

## The checksum

Both engines encode each row the same way and hash the rows in the declared order, so the two
checksums agree only when the rows do. Every value that is not a string is written as an integer
both engines compute alike: a double as `round(x × 10^scale)`, a timestamp as its count of units
since the epoch, a date as days since 1970-01-01. A string is prefixed with its length in bytes.
Fixed-scale text is not used, because the two engines round ties and format large numbers
differently.

## Recovery

| What happened                      | What reconciliation does                                     | What to do                                                      |
| ---------------------------------- | ------------------------------------------------------------ | --------------------------------------------------------------- |
| A partition's files are missing    | Reports the partition missing; the archive is unclean.       | Restore the files; the archive accepts no new export.           |
| A partition's files are unreadable | Reports the partition unreadable with the reason.            | Restore the original files, or migrate the dataset to the lake. |
| A partition's rows or size differ  | Reports a mismatch; the files and manifest stay as they are. | Restore the original files, or migrate the dataset to the lake. |
| The archive has no manifest        | Refuses the archive.                                         | Point at the dataset root that holds its manifest.              |

## Limits

- The archive package writes nothing: it cannot export or repair a partition. New history comes
  only from the lake's curated export.
- No archive dataset is registered in the lake catalog: registration hands its files to compaction
  and expiry, which its read-only licence and classification policy forbids. It retires when its
  last dataset is migrated and reconciled, after `verify_handover` reports it retirable.
- Each checksum builds one string per partition in DuckDB. A day of minute bars is well within
  that; a much larger partition should be split finer.
- A double that is NaN, infinite, or too large for an integer at its scale cannot be encoded;
  reconciliation reports the partition unreadable or a mismatch.

Back: [Data Platform Guide](README.md)
