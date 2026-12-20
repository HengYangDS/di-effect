# Design: Lake-Side Export from DolphinDB into DuckLake and Warm-Back to the OLAP Holder

## Context

DR-0060 fixed the export from DolphinDB to the lake as a lake-side pull by Arrow through the
DolphinDB Python API, one closed trading-day partition at a time, with the data and its manifest
rows in one DuckLake transaction, a high-water mark and a fingerprint. It also fixed the write
discipline that answers the reproduced DuckLake issues: each table has one writer, a revision
appends a new row and revision in the lake is append-only, expiry is long and global, inlining is
off on exported tables, and the facts are a few wide tables partitioned by trading day. Snapshot
ids are the cursors and the backtrace pins, and two conversions govern the round trip:
timezone-aware timestamps become exchange-local naive timestamps, and DECIMAL128 travels as strings
and is cast with `decimal128(s, scale)` in DolphinDB. DR-0061 assessed ClickHouse for the
OLAP layer, with two candidate bridges from DuckLake (Parquet through the `s3` table function, or
Arrow through DuckDB uploaded to ClickHouse), and required warm-back to ClickHouse to be idempotent
by the high-water mark because ClickHouse has no general multi-table transaction. DR-0064 records
the owner's correction that ClickHouse is the primary warehouse candidate when DolphinDB is not
used, within the complete replacement stack; this Change still adds ClickHouse as the second OLAP
holder of the DR-0060 design. DR-0062 measured both bridge paths exactly on loopback and left the choice to this
Change. This Change implements the exporter and warm-back, names the bridge in DR-0063 and proves
the behaviour with tests before the delta Changes declare it. It cites `DR-0060`, `DR-0061`,
`DR-0062`, `DR-0063` and `DR-0064`.

## Goals / Non-Goals

**Goals.**

- Export closed trading-day partitions from a DolphinDB table into DuckLake: pull by Arrow, convert
  to the lake's types, verify the written rows, and append the manifest row in one transaction.
- Record per partition its rows, high-water mark and fingerprint, and make a repeated export a
  no-op and a later addition to a closed partition an appended revision.
- Enforce the DuckLake write discipline in code and prove it with tests.
- Warm back from a pinned lake snapshot to either OLAP holder (DolphinDB or ClickHouse), idempotent
  by the recorded high-water mark and fingerprint, and verify the loaded rows against the manifest
  fingerprint.
- Name the DuckLake bridge for ClickHouse in DR-0063 and update DR-0061 and DR-0062 in part; record
  the owner's corrected scope in DR-0064 and mark the replaced sentences of DR-0061.

**Non-Goals.**

- No `data-platform`, `research-lake`, `research-factors` or `archive-lake` requirement delta; those
  land with the later Changes of DR-0060's sequence.
- No DolphinDB-side gates (Orca, checkpoint recovery, exactly-once, licence, OIDC, HA write rate).
- No catalog provisioning or DuckLake extension management; the caller attaches the catalog.
- No scheduling or daemon; the exporter and warm-back are called per run.
- No deletion of DolphinDB partitions and no Parquet export plugin.
- No ClickHouse server in the integration stack; the ClickHouse target's wire exchange is tested
  with a double, and its server-side round trip rests on the DR-0062 measurement.

## Architecture

### 1. One semantic owner per behaviour

| Behaviour                                                             | Semantic owner                                                           |
| --------------------------------------------------------------------- | ------------------------------------------------------------------------ |
| What an exported lake table holds and how its stamp is computed       | `io.storage.lakehouse.dataset` and `io.storage.lakehouse.encoding`       |
| Pulling closed partitions from DolphinDB                              | `io.connectors.database.dolphindb.lakehouse.DolphinDbLakeSource`         |
| Converting source rows to lake types and stamping them                | `io.storage.lakehouse.encoding` (`duckdb_converted_sql`, `duckdb_stamp`) |
| The export transaction, manifest rows, revisions and write discipline | `io.storage.lakehouse.export`                                            |
| Reading the manifest at a snapshot and driving warm-back              | `io.storage.lakehouse.warmback`                                          |
| Loading rows into DolphinDB with its conversions and mark ledger      | `io.connectors.database.dolphindb.lakehouse.DolphinDbWarmBackTarget`     |
| Loading rows into ClickHouse over the chosen bridge and mark ledger   | `io.connectors.database.clickhouse.lakehouse.ClickHouseWarmBackTarget`   |
| HTTP exchange                                                         | `di_effect_adapters.network.http.send_http_request`                      |
| The DuckLake transaction and conflict retry                           | `io.storage.ducklake.run_ducklake_transaction`                           |
| The bridge choice and its rationale                                   | DR-0063                                                                  |

### 2. The bridge: Arrow through DuckDB

The warm-back reads the lake with DuckDB, the lake's native reader, at the pinned snapshot as an
Arrow table, serializes it as an Arrow IPC stream and uploads it to ClickHouse over HTTP with
`INSERT INTO … FORMAT ArrowStream`. The `s3` table function would read Parquet files, not a
DuckLake snapshot: resolving the snapshot's file list, schema versions and delete files would
reimplement DuckLake's reader in the exporter, needs object-storage credentials in ClickHouse, and
its cross-host read path is unmeasured (DR-0062). The Arrow path was measured end to end on
loopback in DR-0062 (one million rows in 0.144 to 0.178 seconds, decimal(38,9) exact,
DateTime64(6) values exact), keeps the snapshot id as the lake's cursor, and shares the Arrow
carrier with warm-back to DolphinDB, which receives pandas because the server refuses a pyarrow
table.

### 3. The exported table and its stamp

A `LakeDataset` declares the table's name, its partition column (a `DATE` column of the table
holding the trading day), its columns and their kinds, its order (the columns that identify a row),
its watermark column, and the exchange-local time zone. Kinds are `string`, `integer`, `double`
with a decimal scale, `decimal` with precision and scale, `timestamp` with unit `ms` or `us` (the
lake stores `TIMESTAMPTZ`, so `ns` is refused as beyond its precision), `date` and `boolean`. The
declaration renders the DuckDB types: `VARCHAR`, `BIGINT`, `DOUBLE`, `DECIMAL(p, s)`,
`TIMESTAMP WITH TIME ZONE`, `DATE`, `BOOLEAN`.

The stamp of a partition is `PartitionStamp(rows, high_water_mark, fingerprint)`:

- **Fingerprint, lake encoding v1.** Each row is one line of text: a string is
  `<UTF-8 byte length>:<value>`; an integer is its decimal form; a double declared at scale `k` is
  `round(x * 10^k)` as a decimal integer, carried through `DECIMAL(38, 0)` so the scaled value is
  not bounded by `BIGINT`; a decimal is its fixed-scale text; a timestamp is its
  count of the declared unit since the epoch (for `TIMESTAMPTZ` the UTC instant); a date is its
  count of days since 1970-01-01; a boolean is `1` or `0`; a null is an empty field. Fields join
  with `|` in declaration order and rows with `\n` in the declared order. The fingerprint is the
  lowercase hex MD5 of the UTF-8 text. The length prefix keeps a separator inside a value from
  forging a boundary.
- **High-water mark.** The encoded maximum of the watermark column, as text.
- **Rows.** The partition's row count.

The same encoding is rendered in DuckDB by `io.storage.lakehouse.encoding`. The order columns must
be a key with no null: the exporter refuses a partition otherwise, because the fingerprint is only
defined over a unique order.

### 4. Export path

`export_lake(connection, dataset, source, *, through, days=None, alias="lake", expiry="3650 days")`
runs on a DuckDB connection that already has the lake catalog attached. `source` is a `LakeSource`:
`describe()` names the engine and version, `partitions(dataset, through)` lists the days the source
holds up to `through`, and `fetch(dataset, day)` returns the day's rows in the source's own types
(naive exchange-local timestamps, exact decimals).

For each chosen day, one `run_ducklake_transaction` does all of the following, so the data rows and
the manifest row commit together or not at all:

1. Create the manifest table `lake_export_manifest` and the dataset table when absent, and set the
   dataset table's partitioning by its trading-day column once, at creation.
2. Read the latest manifest revision of the day.
3. Pull the day from the source, register it, and convert it to the lake types: a naive timestamp
   becomes `timezone(<zone>, ts)` (`TIMESTAMPTZ`); a decimal is cast to its `DECIMAL(p, s)`; the
   other kinds are cast to their lake type.
4. Check the order is a key and stamp the converted rows.
5. When the latest manifest row holds the same stamp, write nothing.
6. When the day has no manifest row, append the rows, restamp the lake partition and require it to
   equal the stamp, then append the manifest row with revision 1.
7. When the day has a manifest row with a different stamp, the source changed a closed partition.
   Rows the source removed or changed are refused and nothing is written; rows the source added
   under new order keys are appended, the lake partition is restamped and required to equal the
   new stamp, and a manifest row with the next revision is appended.

The manifest table is append-only. Its rows are `(dataset, partition_day, revision, rows,
high_water_mark, fingerprint, engine, engine_version)`. The latest revision of a partition is the
row with the greatest revision. `export_lake` returns the days it published (first export or
revision) and the days it found unchanged.

### 5. DuckLake write discipline

The exporter is the one writer of the tables it exports; a second exporter on the same table is
separated by DuckLake's conflict check and the transaction's retry. It enforces the rest of the
discipline itself:

- **Append only.** It issues `INSERT` and `CREATE TABLE IF NOT EXISTS` and `ALTER TABLE … SET
PARTITIONED BY` at creation; it never issues `DELETE`, `UPDATE` or `REPLACE`. A revision appends
  the added rows and a manifest row.
- **Inlining off.** It sets the catalog option `data_inlining_row_limit` to `0`.
- **Long global expiry.** It sets the catalog option `expire_older_than` to the `expiry` interval
  (default `3650 days`), a catalog-wide option because DuckLake has no per-table expiry.
- **Partitioned by trading day.** Each exported table is partitioned by its declared trading-day
  column; the declaration refuses a partition column that is not a `DATE` column of the table.

The options are set before the first transaction of a run; the function is idempotent.

### 6. Warm-back path

`warm_back(connection, dataset, target, *, through, snapshot=None, alias="lake")` reads the
manifest at the pinned snapshot (`AT (VERSION => snapshot)`; the current state when `snapshot` is
`None`) and takes the latest revision of each partition up to `through`. For each partition in day
order it asks the target for its recorded high-water mark and fingerprint. When both equal the
manifest's, the partition is unchanged and skipped. Otherwise it reads the partition at the same
snapshot into a DuckDB relation with the lake types and calls `target.load`; the target replaces
the holder's rows of that day and returns the rows it reads back in the lake's Arrow types (UTC
instants for timestamps). The warm-back stamps the read-back rows with the lake encoding and
requires rows, high-water mark and fingerprint to equal the manifest's; only then it calls
`target.record` to store the mark and fingerprint. A revision can keep the high-water mark — a
late row under an older watermark, or a date watermark — so the fingerprint is compared too. A
crash before `record` leaves the old stamp, so the next run reloads the partition and replaces its
rows again. A warm-back of several tables calls `warm_back` once per table, and each partition's
recorded stamp makes every call idempotent, which is what ClickHouse needs because it has no
multi-table transaction.

The target protocol is three methods: `loaded(dataset, day) -> tuple[str, str] | None` returning
the recorded high-water mark and fingerprint, `load(dataset, day, rows) -> object` and
`record(dataset, day, *, high_water_mark, fingerprint)`. Rows pass to the holder as a DuckDB
relation, so the lake connection and its Arrow conversion stay in one place.

- **DolphinDB holder.** `DolphinDbWarmBackTarget` reads the relation as a pandas frame, converts
  timezone-aware timestamps to exchange-local naive timestamps, formats decimals as strings, and
  uploads the frame with `run_dolphindb_inline`. The script first casts the uploaded rows into
  `typed`, including the decimal strings with `decimal128(s, scale)`, then deletes the day's rows
  from the target table and appends, so a cast failure leaves the holder's rows in place; it then
  reads the day back and converts the naive timestamps to UTC instants for the round-trip stamp.
  Its ledger is a DFS table `(dataset, day, revision, high_water_mark, fingerprint)` in the data
  database; the recorded stamp is the highest revision's high-water mark and fingerprint.
- **ClickHouse holder.** `ClickHouseWarmBackTarget` reads the relation as an Arrow table and
  serializes it as an Arrow IPC stream before it changes the holder, so a conversion failure
  leaves the day in place. It then deletes the day's rows with `ALTER TABLE … DELETE … SETTINGS
mutations_sync = 2` and posts the stream to `INSERT INTO … FORMAT ArrowStream`, so a crash
  between the two steps is repaired by the next run, which repeats both. Its ledger is a
  `ReplacingMergeTree` table keyed by `(dataset, day)` holding the high-water mark and
  fingerprint, read with `FINAL`. Rows read back with `FORMAT ArrowStream` are already in lake
  types: `DateTime64(6)` returns UTC instants and `Decimal128(s)` exact decimals.

The export side and the warm-back side both use one conversion helper from the lake's own types to
the source's warehouse types (`duckdb_converted_sql`), so the round trip is checked against the
same encoding the exporter stamped.

## Decisions

### 1. Why the bridge is Arrow through DuckDB

See section 2. The alternatives and their reasons are in DR-0063 and in "Alternatives Rejected"
below.

### 2. Why the manifest is a lake table appended in the same transaction

DR-0060 requires the data and its manifest rows to commit together. A separate manifest file or a
database would need a two-phase commit; a DuckLake table commits with the data in the snapshot, so
the manifest is readable at the same pinned snapshot as the rows it names. Snapshot ids remain the
cursors: a reader pins the manifest and the data with the same `AT (VERSION => n)`.

### 3. Why a changed closed partition splits into appends and refusals

The write discipline makes revision in the lake append-only and forbids `DELETE` and `UPDATE`,
which also conflict under #1895. A closed partition that gains rows under new order keys is a
revision that appends those rows; a closed partition whose exported rows were changed or removed
cannot be expressed by appending and is refused rather than rewritten.

## Alternatives Rejected

- **Parquet files read by ClickHouse through the `s3` table function.** It reads files, not a
  DuckLake snapshot; applying the snapshot's file list and delete files would reimplement the
  lake's reader, it needs object-storage credentials in ClickHouse, and its cross-host path was
  not measured (DR-0062). Not chosen; the site can still read the lake's Parquet files when a
  direct object-store path is measured.
- **A native DuckLake reader in ClickHouse.** Issue ClickHouse#103709 is open (DR-0061).
- **A third bridge.** DR-0062 adds no third path.
- **Refusing every change to an exported partition.** A closed partition that gains rows is the
  append-only revision the discipline expects; refusing it would leave added facts out of the lake
  with no append-only way in.
- **Deleting and re-inserting a partition in the lake to revise it.** A concurrent DELETE and
  INSERT on one table conflicts even on disjoint partitions (#1895, reproduced).
- **Writing warm-back through a second lake connection or a dual write.** DR-0060 rules out dual
  write; warm-back reads one pinned snapshot and writes only the holder.

## Risks / Trade-offs

- **The bridge transfers through the exporter host.** One HTTP request per partition carries the
  Arrow stream from the warm-back host to ClickHouse; cross-host bandwidth and latency are not
  measured. Revisit if transfer becomes the bottleneck or a native reader lands.
- **The ClickHouse target holds no transaction.** A crash between delete, insert and mark leaves
  the mark behind the data, so the next run reloads the partition; readers of the holder during
  the reload see the partition incomplete or empty for that moment.
- **Rows read back from ClickHouse carry UTC instants.** The lake stores `TIMESTAMPTZ` instants, so
  the stamp matches; a holder declaring a different timestamp kind would not.
- **DolphinDB has millisecond `TIMESTAMP` and nanosecond `NANOTIMESTAMP`.** The lake's
  `TIMESTAMPTZ` keeps microseconds; a nanosecond source column is refused rather than truncated.
- **The ClickHouse target's wire exchange is tested with a double.** Its server-side round trip
  rests on DR-0062's loopback measurement, not on an automated service test.

## Verification

- Unit tests in the default environment exercise every new module with DuckDB and doubles for
  pyarrow, pandas and the holders: the declaration and its refusals; the encoding against an
  independent Python reference; the export with a real DuckDB connection standing in for the lake
  catalog (manifest, stamps, revisions, refusals, the discipline statements and options); warm-back
  with a target double; the DolphinDB source and target scripts with a recording session; the
  ClickHouse target's HTTP exchange with a recording request.
- `tests/integration/di_effect_data/test_ducklake_lakehouse.py`, in the `ducklake` session and
  listed in `DUCKLAKE_TESTS`, runs the export and warm-back against a real DuckLake catalog with
  pyarrow: partitions, the manifest in the same snapshot as the data, the catalog options, the
  partition expression, a repeated export, an appended revision, a refused changed row and a
  snapshot-pinned warm-back.
- `tests/services/heavy/test_lakehouse_export.py` exports closed days from the stack's DolphinDB
  into a DuckLake catalog, appends a revision, warms a day back to a DolphinDB target table and
  reloads it.
- `ethos lane format --check`, the repository's lint, types and import contracts, and
  `openspec validate --all --strict --json` pass on the Change.
- An independent review of the whole Change before archive raised three findings, all answered in
  code: warm-back compares the recorded high-water mark and fingerprint, so a revision that keeps
  the mark is loaded; both holders build the payload before they delete the day; and scaled
  doubles encode through `DECIMAL(38, 0)`. Its two cleanups — sharing the DolphinDB table-source
  scaffolding with the archive exporter, and moving the test helpers duplicated between
  `test_export.py` and `test_warmback.py` into `tests/_lakehouse.py` — are left out of this
  Change.
