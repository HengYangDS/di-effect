# Design

## Context

See `proposal.md` for why, and `specs/archive-lake/spec.md` for the obligations. This section holds
only the constraints that shape the approach.

- The approved lakehouse design of 2026-12-07 (`build/evidence/platform-selection/`, local) fixes the
  layout: `<root>/<dataset>/<partition column>=<ISO date>/part-<n>.parquet`, one `_manifest.json`
  per dataset written last, reconciliation by an engine other than the writer, quarantine under
  `_quarantine/`, and one writer per dataset. This Change implements that layout; where it departs
  from the document's text, the decision below says so and why.
- Measured against DolphinDB 3.00.6 and DuckDB 2.0.1 while writing this design:
  - Fixed-scale text formatting disagrees between the engines (`0.03125` at four decimals, `1e20`,
    and DolphinDB's `SSSSSS` pattern, which pads milliseconds instead of printing microseconds).
  - Integers agree: `round(x * 10^k)` rounds half away from zero in both; `long(ts)` in DolphinDB
    equals DuckDB's `epoch_ms` or `epoch_ns` at the column's own unit; `int(date)` equals DuckDB's
    day difference from 1970-01-01; `strlen` and `md5` agree on UTF-8 bytes.
  - DolphinDB's `string()` of a null integer, double, timestamp or date is an empty string, and a
    DolphinDB string has no null distinct from `""`.
  - Non-null strings sort identically in both engines (byte order); nulls sort first in DolphinDB
    and last in DuckDB.
  - The Python client returns an `INT` or `LONG` column that holds a null as `float64`, a
    `TIMESTAMP` as `datetime64[ns]`, and a `DATE` as `datetime64[ns]`. `pyarrow.Table.from_pandas`
    with an explicit schema restores `int64`, `timestamp[ms]` and `date32`, and refuses a lossy
    conversion.
  - One day of bars at realistic size (5,000 instruments × 240 bars, 1.2 million rows): the
    DolphinDB digest on the server and the DuckDB digest over the Parquet file both completed, and
    their checksums were equal. Writing the same Arrow table twice gave identical Parquet bytes.
  - `long()` of a double beyond the `LONG` range saturates silently in DolphinDB; DuckDB's cast
    raises.

## Goals / Non-Goals

**Goals:**

- One module that owns the archive's contract, so a caller states what a dataset is and the module
  decides what is published, what is trusted and what is quarantined.
- A warehouse joins through a narrow source protocol; DolphinDB is the first source.
- A scheduled export and a scheduled reconciliation, projected into Dagster through the kit's
  existing orchestration projection, with every path, endpoint and credential from configuration.

**Non-Goals:**

- The week of daily runs that accepts phase 1. It needs an environment the owner chooses; this
  Change delivers what that run executes.
- Object storage, replication and its manifest-then-files check (phase 4). The archive here is a
  POSIX filesystem tree.
- Late corrections. A published partition is never rewritten (D4); a correction workflow is its own
  decision.
- A reader API. Consumers read Parquet with any engine; the guide states the manifest rule they
  must follow.
- DolphinDB's server-side Parquet plugin. The base image does not hold it, and the client path
  measured fast enough (Context).

## Decisions

### D1 — An engine-neutral contract module, with the warehouse behind a source protocol

`di_effect_data.io.storage.archive` is a package of five modules, each with one owner:

| Module | Owns |
| --- | --- |
| `dataset` | `ArchiveColumn`, `ArchiveDataset`, the column kinds, the Arrow schema, `PartitionDigest`, `ArchiveError` |
| `encoding` | encoding v1's rule and its DuckDB rendering; the DuckDB digest over a partition's files |
| `layout` | the paths under a root and the writer lock |
| `manifest` | the manifest record, its byte-stable serialisation and its atomic replacement |
| `export` / `reconcile` | the two operations and their result records; `ArchiveSource` lives with `export` |

A warehouse implements `ArchiveSource`: `describe()`, `partitions(dataset, through)`,
`digest(dataset, day)` and `fetch(dataset, day)`. The DolphinDB implementation is
`di_effect_data.io.connectors.database.dolphindb.archive.DolphinDbArchiveSource`, which needs only
an object with `run_inline(script, params)`; the adapters' `DolphinDbSession` is one.

*Alternative considered:* promote the pilot's single DolphinDB exporter. Rejected: the manifest,
the verification and the quarantine belong to the archive, not to the warehouse, and a second
warehouse would copy them. Where the extension joins: a second warehouse implements `ArchiveSource`
and renders encoding v1 in its own dialect; nothing in `archive` changes.

`tool-survey "export warehouse table partitions to Parquet archive with manifest and cross-engine
checksum reconciliation and quarantine"` found no installed skill, library entry or agent-native
CLI that covers this: its matches were writing, diagram and office tools. The candidates the
lakehouse design compared fall short for stated reasons: DolphinDB's Parquet plugin is absent from
the base image and verifies nothing; Dagster asset checks would bypass the kit's projection; pandera
validates rows in one process and cannot compare two engines (it is phase 3's boundary check). So
the module is built.

### D2 — Encoding v1 writes every value that is not a string as an integer

| Kind | Arrow type | Encoded as |
| --- | --- | --- |
| `string` | `string` | `<UTF-8 byte length>:<value>`; null and `""` both encode as `0:` |
| `integer` | `int64` | decimal |
| `double` (with `scale` 0–9) | `float64` | `round(x × 10^scale)` as a decimal integer, half away from zero |
| `timestamp` (with `unit` ms, us or ns) | `timestamp[unit]` | the count of units since the epoch |
| `date` | `date32` | days since 1970-01-01 |

A null that is not a string encodes as an empty field. Fields join with `|`, rows with `\n` in the
canonical order, and the checksum is the lowercase hex MD5 of the result.

The length prefix means a `|` or a newline inside a value cannot forge a field or a row boundary.
Strings fold null into `""` because DolphinDB cannot tell them apart (Context).

*Alternative considered:* the lakehouse design's fixed-scale text (`0.0000`, microsecond
timestamps). Rejected on measurement: it disagrees on rounding ties, on large magnitudes and on
sub-second timestamps (Context). This supersedes section 5.1's encoding note and section 5.4's
microsecond watermark: the watermark is the encoded maximum of the watermark column, an epoch
count at the unit the manifest declares. That keeps 5.4's intent, a declared precision rather than
an inherited one. The manifest stores it as a string because a nanosecond count exceeds the
integers a JSON reader keeps exactly.

The rule is written once, here and in the `encoding` module's docstring. Each engine renders it in
its own dialect: DuckDB's rendering lives in `encoding`, and DolphinDB's in the DolphinDB source.
Agreement between the two renderings is proved, not assumed: the services test exports a dataset
holding every hard case (a tie at the declared scale, millisecond timestamps, a null integer, an
empty string, a UTF-8 string, a `|` inside a value) and reconciles it.

### D3 — The declaration fixes the file schema; the source must match it

`ArchiveDataset` declares its name, partition column, columns with kinds, canonical order and
watermark column. Names are SQL identifiers (`[A-Za-z_][A-Za-z0-9_]*`), because both renderings
interpolate them. The order columns must be declared columns, and the watermark column must be a
`timestamp` or `date` column.

The file holds the declared columns and not the partition column, which the Hive path carries; a
file that also held it would give a Hive-aware reader two columns of one name. The export writes
exactly the Arrow schema derived from the declaration, and refuses a fetched table with any other.

`DolphinDbArchiveSource` reads the table's column types (`schema(t).colDefs`) and refuses a
declaration that does not match: `string` over `SYMBOL` or `STRING`; `integer` over `SHORT`, `INT`
or `LONG`; `double` over `DOUBLE`; `timestamp` in ms over `TIMESTAMP` and in ns over
`NANOTIMESTAMP`; `date` over `DATE`; and a `DATE` partition column. DolphinDB has no microsecond
type, so a `us` declaration has nothing to match and is refused. A type the table holds but the
encoding does not cover (`FLOAT`, `CHAR`, `DATETIME`) is refused by name, rather than encoded in a
way nobody measured.

### D4 — Stage, verify, then publish; the archive is append-only

An export, holding the dataset's lock:

1. Reads the manifest, or starts an empty one, and refuses if its canonical section differs from
   the declaration. A changed declaration is a new dataset.
2. Chooses the days: every source partition up to `through` that the manifest does not list, or
   the caller's explicit days, each of which must be on or before `through`.
3. For each day, takes the source's digest, compares it with the manifest's entry when the day is
   listed (equal: nothing to do; different: refuse), fetches the rows, writes
   `_staging/<run>/<column>=<day>/part-0.parquet` with the declared schema, recomputes the digest
   over that file with DuckDB, and refuses on any difference.
4. Once every day is staged and verified, renames each staged directory into place, replacing a
   directory the manifest does not list (an unlisted directory is untrusted by contract: what a
   crashed run left), then writes the manifest through a temporary file and `os.replace`.
5. Removes the staging directory.

A failure in steps 1–3 leaves the published tree and the manifest untouched. A crash in step 4
leaves directories that the manifest does not list, so readers ignore them and the next run
replaces them.

A listed partition is never rewritten, because rewriting has a window in which a reader that has
already read the manifest finds no files, and because the design calls the archive append-only.
The source's own digest is compared first, so a warehouse that changed a published day is refused
before any file is written.

*Alternative considered:* write in place and rely on the manifest being written last. Rejected: a
reader that globs the Hive paths would see half-written files, and a crashed run would leave files
the next run could not tell from published ones. *Alternative considered:* overwrite a listed
partition on re-export, as a backfill. Rejected for this phase for the reasons above.

### D5 — One writer per dataset, held by an operating-system file lock

`_writer.lock` in the dataset's directory is taken without waiting through
`di_effect_stdlib.runtime.system.file_lock` (the `filelock` package). A second export or
reconciliation finds it held and raises `ArchiveError` before reading anything. The operating
system releases the lock when its process ends, so a crashed run never leaves the dataset held.

*Alternative considered:* an `O_EXCL` marker file. Rejected: a crash leaves it behind, and telling a
stale marker from a live one needs a liveness rule that a lock gets from the kernel for free. Where
the extension joins: object storage (phase 4) has no file lock, and a conditional write takes this
module's place there.

### D6 — Reconciliation quarantines and unlists, so the next export repairs

Reconciliation, holding the same lock, refuses when the manifest is absent: an archive with nothing
to vouch for is far more often a misconfigured root than an empty one, and a check that reports
clean on the wrong directory would report clean forever. For each listed partition it checks that
every listed file exists with its listed size, then recomputes rows, watermark and checksum with
DuckDB. A finding is one of `missing`, `unreadable` or `mismatch`, with the fields that differ.

For every finding it first writes the manifest without those entries, so no reader trusts them from
that moment, and then moves each partition's directory to `_quarantine/<column>=<day>.<suffix>/`
beside a `finding.json` holding the finding and the manifest entry it replaced. A crash between the
two steps leaves an unlisted directory, which the next export replaces.

Because the default export publishes every closed source partition that the manifest does not list,
the next scheduled export writes a quarantined day again, and the next reconciliation checks it. A
corruption is therefore caught, reported, and repaired without an operator, and the quarantine
keeps the damaged copy for diagnosis.

*Alternative considered:* leave the entry in the manifest and only move the files. Rejected: the
default export would never write the day again, and readers would find a listed partition without
files.

### D7 — The manifest holds only what the source and the declaration determine

```json
{
  "canonical": {
    "columns": [{"kind": "string", "name": "instrument"}, {"kind": "timestamp", "name": "ts", "unit": "ms"}],
    "encoding": "v1",
    "order": ["instrument", "ts"],
    "watermark": "ts"
  },
  "dataset": "bars",
  "partition_column": "dt",
  "partitions": {
    "2026-01-02": {"checksum": "…", "files": [{"bytes": 41234, "path": "part-0.parquet"}], "rows": 2000, "watermark": "1767318540000"}
  },
  "source": {"engine": "dolphindb", "version": "3.00.6"}
}
```

It is serialised with sorted keys and a two-space indent, so the same content gives the same bytes
and a re-export from an unchanged warehouse leaves the manifest byte for byte equal. The lakehouse
design's `query_id` is dropped because it would change on every run; its `schema_version` is
replaced by the canonical columns, which say more and cannot drift from what was encoded.

### D8 — The schedule is a kit pipeline projected into Dagster; settings are read when a step runs

`examples/data_platform/archive/` declares the bars dataset and two pipelines, `archive_bars_export`
and `archive_bars_reconcile`, each one step on its own daily schedule, the reconciliation an hour
after the export. They are compiled once and projected into Dagster through
`build_dagster_projection_bundle`, and the examples' Dagster code location merges them with the
others.

Each step reads its settings from the environment when it runs, not at import, so the code location
loads without credentials. The settings are the archive root, the DolphinDB endpoint, user,
password, database and table, and the timezone in which a day closes. A missing variable fails the
step naming it; nothing falls back to a built-in value. The export publishes through yesterday in
that timezone. The reconciliation step raises when the archive is not clean, so the Dagster run
fails and shows the findings.

*Alternative considered:* Dagster partitions and asset checks. Rejected: the kit projects steps into
jobs, and a Dagster-native asset graph would bypass the projection every other example uses. The
export's own "every closed partition the manifest does not list" rule already gives what Dagster
partitions would: catch-up after a missed day, and repair after a quarantine.

### D9 — Where each obligation is proved

| Proof | Environment | Covers |
| --- | --- | --- |
| Unit tests | the default test environment (DuckDB and filelock present, pyarrow absent) | the declaration; encoding v1 checked against an independent Python rendering; the manifest's bytes; the lock; reconciliation over Parquet files written by DuckDB; the export, with pyarrow replaced by a double that writes its file through DuckDB; the DolphinDB source's scripts and refusals over a client double; the example's settings, steps and pipelines |
| Integration tests, skipped without pyarrow | the `services` group, which gains the data package's `archive` extra | what only the real pyarrow proves: the files carry the declared types, a Hive-aware reader types the day as a date, a repaired day is rewritten with the same bytes, and another Arrow type is refused |
| Services test | `tests/services/heavy`, against the Compose stack's DolphinDB | the whole spec end to end with the real warehouse, including the hard encoding cases and a deliberate corruption caught and repaired |

The default proof does not install pyarrow, and adding it to the `test` group would change what
every unit test imports. The double replaces the library alone, so the export's own logic runs in
every proof, and the real library's part runs where the services tests run.

### D10 — The `archive` extra names what the module needs

`di-effect-data[archive]` combines the data package's `duckdb` and `pyarrow` extras with
`di-effect-stdlib[filelock]`; every one of them already resolves in `uv.lock`. The DuckDB entry of
the data runtime registry gains the capability `archive.verify` and the pyarrow entry
`archive.write`, so a missing library fails with the repository's usual message naming the
feature.

## Risks / Trade-offs

- **The digest builds one string per partition in both engines.** At 1.2 million rows that is tens
  of megabytes, and both engines handled it (Context). A partition of ticks may be a hundred times
  larger. →
  Partition ticks finer, or add a chunked digest as encoding v2; the manifest names the encoding, so
  the two can coexist.
- **Listing source partitions scans the partition column.** Fine for years of daily bars; slower for
  ticks. → A `since` bound on `partitions` is the extension.
- **A double that is NaN, infinite or beyond the integer range at its scale cannot be encoded.**
  DuckDB refuses the cast, so the staged verification fails and the export refuses the day: the
  failure is loud, never a silent saturation.
- **The real pyarrow writer is not exercised in the default proof.** → Its part runs in the
  services session (D9); the export's logic runs in every proof with the library replaced.
- **The examples' Dagster code location does not load under the locked Dagster.** Measured with
  Dagster 1.13.32: the hot-path projection's event sensor passes both a job and a job list, which
  Dagster refuses, so the whole module fails before the archive's definitions are reached. The
  archive's own projections load and run their steps. → The defect predates this Change and is
  fixed in its own; the week of daily runs needs that fix, or a code location of its own.
- **Staging holds a whole run before publishing.** A backfill of many days needs that much free
  space beside the archive. → A backfill is split into windows by the caller.
- **A file lock is only as good as the filesystem's locks.** Local filesystems honour them; network
  filesystems vary. → The archive root is local in this phase; phase 4 replaces the lock (D5).

## Migration Plan

Additive: one package, one connector module, one extra, two registry capabilities, one example, a
guide page and tests. Nothing existing changes shape. Rollback removes them; the archive trees an
operator created are plain Parquet and a JSON manifest, readable without this code.
