---
subject: di-effect:decision:dolphindb-primary-lakehouse
role: decision
state: canonical
decision_id: DR-0060
decision_status: accepted
date: 2026-12-19
relations:
  current_owner:
    - ../../openspec/specs/data-platform/spec.md
    - ../../openspec/specs/archive-lake/spec.md
    - ../../openspec/specs/research-lake/spec.md
    - ../../openspec/specs/research-factors/spec.md
  updates: DR-0059
  updated_by:
    [
      DR-0061,
      DR-0065,
      DR-0067,
      DR-0068,
      DR-0069,
      DR-0070,
      DR-0071,
      DR-0072,
      DR-0073,
      DR-0074,
      DR-0075,
      DR-0076,
      DR-0078,
      DR-0079,
      DR-0081,
      DR-0082,
      DR-0083,
      DR-0084,
      DR-0085,
      DR-0086,
      DR-0090,
      DR-0094,
      DR-0096,
    ]
---

# DR-0060: DolphinDB as the Primary Warehouse and Compute Hub, With DuckLake as the Open Lakehouse

## Context

DR-0059, accepted on 2026-12-18, made the open-format lake on object storage the one historical
authority and DolphinDB a rebuildable serving projection. A further survey of DolphinDB 3.x
(server 3.00.6) and a set of proof-of-concept runs on a local MinIO and PostgreSQL 17.12 stack
changed the picture: DolphinDB 3.x runs the intraday chain in one cluster, with HA stream tables
as the entry, Orca stream graphs for computation, TSDB, PKEY, IOT and OLAP for storage and compute
groups for isolation; and the measured DuckLake behaviour fits an open lakehouse for exported
history and lower-frequency data. The repository owner also holds that the lake cannot serve as
the first landing point for minute-frequency or higher data, so intraday ticks and snapshots must
land in the warehouse. On 2026-12-19 the owner reversed the direction: DolphinDB is the primary
warehouse and compute hub, DuckLake is the open lakehouse, and CDC is used throughout. This record
replaces the parts of DR-0059 that state the reverse and adds the rulings of the new direction.
DR-0059 remains accepted for every part not marked replaced.

## Decision

**Two authorities by interval.** DolphinDB is the primary system of record and compute hub for the
window it serves: the first landing point for minute-frequency and higher-frequency data (ticks,
snapshots, orders), streaming computation, replay, factors, backtests and serving. DuckLake is
the open lakehouse: it holds exported older history, raw ODS landing, cross-source comparison and
revision, and research-derived data; it is time-travellable and read by DuckDB, Polars and
agents. Each interval of history has one authority only: DolphinDB owns the service window, the
lake owns the older history that has been exported and reconciled. Data flows one way, from
DolphinDB to the lake; the lake-to-DolphinDB direction is a warm-back when a need arises and never
a dual write. The hot-path fallback of DR-0059 stays: if DolphinDB does not qualify, the hot path
reads the lake directly, and low-frequency bulk data may land in the lake first and be loaded into
DolphinDB for serving.

**Engines and roles in DolphinDB.** One database binds one engine. TSDB holds ticks, snapshots,
bars and narrow factor tables; PKEY holds reference data, entity mapping and upstream database
mirrors fed by CDC, with partial column update since 3.00.5; IOT holds latest values and state;
OLAP holds long-period aggregates and wide daily or financial tables; IMOLTP is an optional
engine for simulated trading; VectorDB and TextDB hold vector and text retrieval. Tiered storage
(`hoursToColdVolume`, `retentionHours`) keeps the older part of the service window in DolphinDB's
own format, read-only after migration; a cold volume is not an open format. The lake becomes the
authority for history older than the service window only after export and checksum reconciliation,
and the DolphinDB partitions past the window are then deleted under the retention contract.

**Streaming and CDC.** High-frequency data enters through HA stream tables and is processed by
Orca as the intraday stream-graph runtime, with stream engines for cleaning, bars, order-book
reconstruction and factors, replay for backtests on the same code path, and unified batch and
stream expressions. Upstream changes enter through CDC: MySQL through `subscribeBinlog` into a
PKEY current state and a separate append-only change table; PostgreSQL and Oracle through
Debezium and Kafka into PKEY (documented for TSDB; the PKEY target is untested); table changes
inside the lake through `table_changes` with persistent cursors, with DuckWake, the
ducklake-cdc-extension and OpenIVM as candidates; files, object storage and APIs have no CDC, and
Duckle is at-least-once. Stream tables are the change log inside DolphinDB. Orca's exactly-once
holds only when every public stream table other than the source is a keyed stream table; HA stream
table writes are not transactional, may repeat and rely on key-column deduplication; HA covers a
node crash, disk failure or unreachable node, not a slow or loaded node.

**Export to the lake.** After a trading-day partition closes, a lake-side exporter pulls the
partition by Arrow through the DolphinDB Python API and commits the data and its manifest rows in
one DuckLake transaction, with a high-water mark and a fingerprint. The Parquet export plugin is
not used: it writes a whole table as one row group, supports no DECIMAL type and does not mark
timestamps as UTC. Snapshot ids are the cursors and the backtrace pins. Two conversions govern
the round trip: timezone-aware timestamps become exchange-local naive timestamps, and DECIMAL128
travels as strings and is cast with `decimal128(s, scale)` in DolphinDB.

**DuckLake write discipline.** Each table has one writer; a revision appends a new row, and
revision inside the lake is append-only; expiry is set long and is global; inlining is off on
exported tables; the facts are few wide tables partitioned by trading day. This discipline is
the recorded answer to the reproduced issues: a concurrent DELETE and INSERT on one table always
conflict, even on disjoint partitions (#1895), and partitioning with sorting can write
out-of-order files (#1894), inline deletes can leave rows pointing at dropped files (#1996) and
filter cardinality estimates can be wrong (#2031). Snapshot expiry is global because DuckLake
1.1 has no per-table expiry (#1892 was not reproduced on DuckDB 2.0.1). Iceberg v2 with
Lakekeeper stays the fallback lake format: writing through PyIceberg and reading through DuckDB
`iceberg_scan` passed, while migration through `iceberg_to_ducklake` failed on the format version
and the DuckDB REST read path failed for lack of credentials.

**Semantics kept from DR-0059.** The following stay in force as DR-0059 states them: the
three-layer time contract with immutable claims and the as-of-k derived view; the retention and
consistency rules; the nine domain objects, four fact shapes, corrections, verdicts and versioned
arbitration rules; three-state quality gates with bounded replacement and waivers; one OIDC
identity, policy as code compiled to native grants, the classification lattice, licence rules and
the independent audit; the orchestration and resource boundary; the frozen archive lake and its
policy; and the lake's two policy zones with the catalog as the boundary. The revision and
traceability semantics stay, while their carrier follows the data's authority: DolphinDB holds
revision, claims and verdicts for the window it serves, and the lake holds them for the data
whose authority is the lake, with revision inside the lake append-only.

## Alternatives Rejected

- **The open-format lake as the one historical authority with DolphinDB as a rebuildable
  projection (the ruling of DR-0059 that this record replaces).** The lake cannot be the first
  landing point for minute-frequency and higher data, and rebuilding the warehouse by full scan of
  the lake adds a path that the business does not need; the owner reversed it on 2026-12-19.
- **Two-way replication or dual write between the warehouse and the lake.** Two writers of one
  fact need a conflict rule and create two authorities; one-way export with warm-back replaces it.
- **Exporting with the DolphinDB Parquet plugin.** It writes one row group for the whole table,
  supports no DECIMAL type and does not mark timestamps as UTC; the lake-side Arrow pull replaces
  it.
- **Real-time streaming export to the lake instead of a closed-partition export.** The lake serves
  long history and research, not the low-latency path; the trading-day cut bounds the manifest and
  the checksum.
- **Several writers revising one DuckLake table concurrently.** A DELETE and an INSERT on one
  table conflict even on disjoint partitions (#1895, reproduced); one writer per table with
  appended revisions replaces it.
- **Per-table history with short global expiry.** DuckLake 1.1 expires snapshots globally and has
  no per-table expiry; a long global expiry with snapshot-id cursors replaces it.
- **Iceberg-to-DuckLake migration as the initial ingestion path.** `iceberg_to_ducklake` rejects
  the Iceberg 1.1 metadata, and the DuckDB REST read path had no usable credentials locally;
  Iceberg stays a fallback format only.
- **ClickHouse as the warehouse instead of DolphinDB.** Not evaluated: the survey covered the
  lakehouse table formats and DolphinDB 3.x, and ClickHouse's column-store OLAP serving role is
  covered by DolphinDB's OLAP engine. It is an unevaluated serving-layer alternative behind the
  same gates, not a rejected one. (Replaced by
  [DR-0061](dr-0061-clickhouse-olap-fallback.md).)

## Consequences and Boundary

This record reverses the first decision of DR-0059; DR-0059 stays accepted and carries a mark
after each sentence and list item that this record replaces. The design is a target. The
`data-platform` specification still makes DolphinDB the primary system of record and SeaTunnel the
primary ingest, and its tests pin the same claims; the ingest mechanism (CDC and stream tables),
the lakehouse export, Orca and the DuckLake discipline change with the Change that builds them,
not by this record.

What is Candidate until a proof gate passes: the lead orchestrator (Dagster or Airflow, on one
fair proof); Kubernetes as deployment substrate and execution shell; Orca as the stream runtime
pending its gates; the lake-side export pipeline and warm-back as built paths; Iceberg v2 with
Lakekeeper as the fallback lake format; DuckWake, ducklake-cdc-extension, OpenIVM, Duckle and
Quack; archive registration; automatic timestamp as-of semantics; the OpenMetadata projection and
agent read path; the DolphinDB MCP server and DolphinX as the agent entry; and IMOLTP for
simulated trading.

The gates that bound the accepted direction are Orca throughput, checkpoint recovery time,
exactly-once conditions, Arrow pull speed and type fidelity, DolphinDB licence billing, OIDC
(DolphinDB documents OAuth, not OIDC), HA stream write rate, cross-host object-storage latency,
and the catalog authorization boundary; added to the measuring list are the DuckLake cleanup
safety on MinIO and the snapshot-scale measurement. The gates and their measured results are
listed in the recording Change. (Added to by
[DR-0065](dr-0065-dolphindb-gate-measurement.md).)

Left to the owner: the length of the service window and of the reproducibility horizon (answered on 2026-12-26, see DR-0078); the
DolphinDB licence and its HA billing (answered on 2026-12-26: existing procurement covers a
trial or official licence, see DR-0082); the initial valid-time horizon, the
compliance-deletion period and the default as-of basis (answered or deferred on 2026-12-26,
see DR-0082); whether row, column and purpose-level
authorization, per-table short-lived credentials, tamper-evident audit and multi-engine writes are
first-slice requirements (answered no on 2026-12-26, see DR-0076); the Kubernetes boundary and data volume; production Airflow use,
on-call, human-wait approval interfaces and the proof scope; the identity provider, multi-team
isolation and sensitive data; and the proof budget and the agent query scope (answered or
deferred on 2026-12-26, see DR-0082). The resources the unproven items need exist and are
deferred to later (see DR-0082).

## Evidence and Revisit

The repository owner decided on 2026-12-19 that DolphinDB is the primary warehouse and compute
hub, DuckLake the lakehouse, and CDC the mechanism throughout, and that the lakehouse cannot be
the first landing point for minute-frequency and higher data. The Change
`dolphindb-lake-fusion-revision` records this decision and the survey behind it.

Facts read: the DolphinDB 3.x official documentation at server 3.00.6; the working trees of
DuckWake, Duckle, OpenIVM and ducklake-cdc-extension; the DeepSeek discussion on the
DolphinDB and lakehouse fusion; DR-0059 and the `data-platform`, `archive-lake`, `research-lake`
and `research-factors` specifications. Measured on a local loopback stack (MinIO and PostgreSQL
17.12 on one host, DuckDB 2.0.1 limited to two threads, DolphinDB 3.00.6 in a container,
Lakekeeper 0.15.3 with PyIceberg 0.12.0 for the Iceberg fallback): DuckLake wrote five million
rows in one trading-day partition in 0.66 seconds and read them in 0.035 seconds; commit median
stayed at 3.9 to 5.1 milliseconds from 10 to 1000 tables and 3.2 milliseconds at 5000 tables;
3650 snapshots committed in 13 milliseconds median and 10000 snapshots in 4.3 milliseconds;
cleanup kept all nine live files with no orphan and identical data; two processes committing 40
appends to one table all succeeded; DECIMAL(18,4), DECIMAL(38,10) and timestamptz round-tripped
exactly; the conflict #1895 and the issues #1894, #1996 and #2031 were reproduced, while the
issues #1847, #1892 and #1105 were not; DolphinDB pulled a one-million-row partition by Arrow in 0.11 seconds
with exact DECIMAL32, 64 and 128 and timezone-naive timestamps; Arrow upload of a pyarrow table
was refused, pandas upload stopped at DECIMAL64 and refused timezone-aware columns, and the
string-to-`decimal128` and exchange-local naive conversions passed with PKEY update and dedup and
a stream-table append of 100000 rows in about one millisecond. These figures show mechanism and
order of magnitude on loopback, not cross-host object-storage latency.

Not yet measured: cross-host latency; behaviour beyond 5000 tables and 10000 snapshots;
DolphinDB licence billing, OIDC, HA stream write rate, Orca throughput, checkpoint recovery time
and the conditions of exactly-once; and the sub-agent capability notes in the survey that were
not individually rechecked. (Added to by
[DR-0065](dr-0065-dolphindb-gate-measurement.md).)

The catalog authorization boundary was measured on a PostgreSQL 17.12 catalog from DuckDB 2.0.1
with the `ducklake` extension `08089b16dc`: a reader role reads metadata and data but writes
nothing, the catalog exposes column statistics and inlined rows, `skip_stats_columns` suppresses
bounds per table for named columns and files written after it is set with no wildcard, and
prefix isolation is not a catalog property. (Added to by
[DR-0067](dr-0067-lake-catalog-authorization-gate.md).)

The catalog scale was measured on a PostgreSQL 17.12 catalog from DuckDB 2.0.1 to 10,000
tables and 50,000 snapshots: the commit median stays at 2.8 to 4.5 ms across table counts and
3.7 to 5.1 ms across snapshot counts, the catalog grows about linearly (about 0.88 KB per
snapshot), and a full scan grows with rows and data files. The million-snapshot point is
extrapolated, not measured. (Added to by
[DR-0068](dr-0068-lake-scale-gate.md).)

The catalog scale at one million snapshots was measured on a PostgreSQL 17.12 catalog from
DuckDB 2.0.1: the window commit median stayed between 4.1 and 5.7 ms from 100,000 to 1,000,000
snapshots, 1,000,000 commits took 5,818.9 s with an overall median of 5.09 ms, the catalog
reached 887.4 MB (about 0.89 KB per snapshot) and the data directory 4.096 GB (4 KiB per
snapshot), a fresh attach stayed at 210 to 268 ms, a full scan of 50 million rows took 48.9 s
and a point read 0.925 s. (Added to by [DR-0069](dr-0069-lake-million-snapshots.md).)

The object-storage prefix isolation boundary was measured on a MinIO DEVELOPMENT.2025-05-24
server from DuckDB 2.0.1 with a PostgreSQL 17.12 catalog: a MinIO user policy on one bucket
prefix lets the credential read and write its own DuckLake table and refuses every data-file
read or write under another prefix with HTTP 403, while the catalog still attaches across
prefixes and a count answers from catalog statistics without touching the data files; a
credential without bucket listing still attaches, reads and writes by path. (Added to by
[DR-0070](dr-0070-lake-prefix-isolation-gate.md).)

The cross-host object-storage latency was measured with DuckDB 2.0.1 and a PostgreSQL 17.12
catalog on the host against MinIO on loopback and moto on loopback and in a Parallels macOS
guest across the VM bridge: moving the object store across the bridge raised the keepalive
round trip to 7.41 ms from 1.33 ms, roughly doubled the commit median to 15.36 ms from 7.38 ms,
and left fresh attach (about 282 ms) and the 5,000,000-row write and scan (0.507 s and 0.398 s)
close to the loopback figures. (Added to by
[DR-0071](dr-0071-lake-cross-host-latency-gate.md).)

The Arrow pull beyond loopback was measured with DolphinDB 3.00.6 on the host and the
Arrow client in the Parallels macOS guest across the VM bridge: a DOUBLE partition of one
million rows took 0.27 to 0.49 s across the bridge against 0.046 to 0.057 s over loopback, a
DECIMAL partition about 2.1 s at both positions, and DECIMAL32, DECIMAL64, DECIMAL128 and
millisecond and nanosecond timestamps arrived with identical values. (Added to by
[DR-0072](dr-0072-lake-arrow-beyond-loopback-gate.md).)

The Arrow upload beyond loopback was measured with DolphinDB 3.00.6 on the host and the Arrow
client in a Parallels macOS guest across the VM bridge: the pyarrow table upload, direct
DECIMAL128 and timezone-aware timestamp refusals and the exact string-to-DECIMAL128 cast,
exchange-local naive timestamp and PKEY dedup and update were the same at both positions; a
1,000,000-row upload took a median of 0.1137 s across the bridge against 0.0219 s on loopback
and a 100,000-row stream-table append stayed under a millisecond at both. (Added to by
[DR-0073](dr-0073-dolphindb-arrow-upload-xhost-gate.md).)

The catalog grant boundary was measured on a PostgreSQL 17.12 catalog from DuckDB 2.0.1: column
privileges on the catalog tables break DuckLake's COPY-based reads and filtered queries, a
row-level security policy on ducklake_data_file enforces a partition-level filter at file
granularity, the statistics tables still show bounds for hidden partitions, a filtered view
works for reads and is auto-updatable, and purpose grants and masking inside data files are not
catalog properties. (Added to by [DR-0074](dr-0074-lake-catalog-grant-boundary.md).)

DolphinDB's own row, column and purpose grants were measured with DolphinDB 3.00.6 on
loopback: the smallest native grant unit is the table, a sensitive column is masked for users
without a column-scoped TABLE_SENSITIVE_VIEW, a row restriction needs an administrator-written
function view granted VIEW_EXEC and holds only for users without a table grant, and no
purpose-scoped grant type exists. (Added to by
[DR-0075](dr-0075-dolphindb-row-column-grants-gate.md).)

The owner answered O3 on 2026-12-26: none of table, column, row or purpose grants, per-table
short-lived credentials, tamper-evident audit and multi-engine writes is a first-slice hard
requirement. On loopback, DolphinDB 3.00.6 issues short-lived user tickets (getAuthenticatedUserTicket,
expiring; createAccessToken is not in this build) and a Postgres 17.12 role with VALID UNTIL
gives the DuckLake catalog a short-lived credential, both user- or catalog-scoped and not per
table; the DolphinDB audit log (text and structured binary) and the DuckLake snapshot history
are not tamper-evident; DuckLake admits concurrent DuckDB writers with conflict detection and
DolphinDB has no writer to the lake. (Added to by [DR-0076](dr-0076-dolphindb-o3-capability-gate.md).)

The owner answered the service window and the reproducibility horizon on 2026-12-26: tick
trades and tick orders stay 10 years in DolphinDB, 3-second snapshots, minute bars and daily
and lower-frequency data stay permanently in DolphinDB, the reproducibility horizon is
permanent, and production requires HA and two replicas. A compression and query probe on
DolphinDB 3.00.6 measured 8.87 bytes per tick row with delta, chimp and lz4 compression
against 17.08 with default LZ4, 48.55 bytes per snapshot row with ZSTD against 84.75, and a
TSDB one-symbol one-hour range query in 1.13 ms against 2.54 ms on OLAP. The owner then
questioned the partition strategy on 2026-12-26: tick and snapshot partition by trade date
and a symbol hash, K-line data uses OLAP with daily and yearly partitions, and wide daily and
financial tables partition by year because columnar storage reads only the queried columns. (Added to by
[DR-0078](dr-0078-dolphindb-storage-query-strategy.md).)

The cold-volume (tiered storage) gate was measured on DolphinDB 3.00.6 community edition on
loopback: with a local cold volume and a retention policy of 960 hours against 168 hours cold,
moveHotDataToColdVolume moved the 15-day-old partition to the cold volume, where it stayed
readable and refused append and delete; a range query took 2.09 ms hot against 1.88 ms cold on
the same disk; a partition in the deletion band was not deleted by the manual migration
function, and setRetentionPolicy accepted an interval not divisible by the partition
granularity. (Added to by [DR-0079](dr-0079-dolphindb-cold-volume-gate.md).)

The S3 cold-volume gate was measured on DolphinDB 3.00.6 community edition with MinIO over
loopback and the AWS plugin installed from the plugin market: with coldVolumes in the s3
scheme and s3Endpoint carrying the trailing HTTP boolean, moveHotDataToColdVolume moved 25
chunks to the bucket as 125 objects (28,844,563 bytes), the chunks became READ_ONLY and
refused update and append!, a one-day sum took 2.04 ms hot against 9.98 ms cold, and
dropPartition deleted the partition's cold objects; the default HTTPS endpoint failed with an
SSL error, warm-back has no function, and the OSS cold volume, a real S3 latency and the
automatic hourly check stay unmeasured. (Added to by
[DR-0081](dr-0081-dolphindb-s3-cold-volume-gate.md).)

The S3 cold-volume path was measured again with moto 5.1.18 at two positions, on host
loopback and in the Parallels macOS guest across the VM bridge: in both, moveHotDataToColdVolume
moved the same 25 chunks in 4.04 s into 125 objects (28,844,563 bytes), the chunks became
READ_ONLY and refused update, and a cold one-day sum took a median of 24.69 ms on loopback
moto against 45.49 ms across the bridge while the hot sum stayed at 2.21 and 2.54 ms; the
round trip to the store rose from 1.82 ms to 4.27 ms. (Added to by
[DR-0084](dr-0084-dolphindb-s3-cold-volume-xhost-gate.md).)

Revisit when the owner answers an open question; when a gate reports, in particular Orca
throughput, checkpoint recovery, exactly-once, the DolphinDB licence, OIDC or the catalog
authorization boundary; when a DolphinDB 3.x release changes stream tables, storage engines or
authentication; when a DuckLake release fixes #1895 or adds per-table expiry, which would lift
part of the write discipline; when the Change that builds the `data-platform`, `archive-lake`,
`research-lake` or `research-factors` deltas lands; or when the Iceberg fallback is needed.

On 2026-12-26 the owner answered the pending confirmation items on the licence, the time
contract, the Kubernetes boundary and data volume, orchestration, on-call, approval
interfaces and proof scope, identity, multi-team isolation and sensitive data, the proof
budget and agent query scope, the ClickHouse replacement stack, the HASH column and the
warm-back path; the resources for the unproven items stay open. (Added to by
[DR-0082](dr-0082-dolphindb-owner-answers.md).)

The automatic tiered-storage check was not observed on DolphinDB 3.00.6 in single-node
mode: after setRetentionPolicy(db, 960, 0, 168) on a local cold volume, 80 minutes including an
hour boundary left the migration-band and deletion-band partitions READ_WRITE with no
recovery task, the cold volume at 6 bytes, and only "Checking scheduled jobs [0]" in the
server log; the manual moveHotDataToColdVolume function is the only observed migration path.
(Added to by [DR-0083](dr-0083-dolphindb-tiered-auto-check.md).)

The automatic tiered-storage check was also not observed in a two-node cluster (agent and
one data node, under the trial licence's three-node cap) on DolphinDB 3.00.6: after
setRetentionPolicy(db, 960, 0, 168) on a local cold volume, 80 minutes including an hour
boundary left the migration-band and deletion-band chunks READ_WRITE with no recovery task,
the cold volume at 6 bytes, and only "Checking scheduled jobs [0]" in the data node log.
(Added to by [DR-0085](dr-0085-dolphindb-tiered-cluster-check.md).)

A second cluster run of the same automatic tiered-storage check on DolphinDB 3.00.6 crossed two
UTC hour boundaries: for 125 minutes after setRetentionPolicy(db, 960, 0, 168) on one
controller, one agent and one data node with a local cold volume, neither band's partition
moved or was deleted, all three chunks stayed READ_WRITE, the cold directory held 6 bytes, and
getScheduledJobs() was empty on the controller and the data node. (Added to by
[DR-0086](dr-0086-dolphindb-tiered-auto-check-125m.md).)

The automatic tiered-storage check was observed on a single-node DolphinDB 3.00.6 server with a
local cold volume: after setRetentionPolicy(db, 960, 0, 168) alone, at 13:16:20 UTC on
2026-12-27 the server checked the range 2026.12.10 : 2026.12.19 and moved partition
/cold24/20261215/2 to the cold volume, and at 13:30:21 UTC purgeOldPartitions dropped
/cold24/20261111/2; the cold volume held 197,539 bytes afterwards and the remaining rows stayed
10,000 per date. (Added to by [DR-0090](dr-0090-dolphindb-tiered-auto-observed.md).)

The automatic tiered-storage check was observed on a two-node DolphinDB 3.00.6 cluster with a
local cold volume: after setRetentionPolicy(db, 960, 0, 168) alone, at 22:25:10 UTC on
2026-12-27 the dnode1 log checked the range 2026.12.10 : 2026.12.19 and moved partition
/coldclus24/20261215/gz to the cold volume, and at 22:51:34 UTC purgeOldPartitions dropped
/coldclus24/20261111/gz; the cold volume held 197,549 bytes afterwards and the remaining rows
stayed 10,000 per date. (Added to by [DR-0094](dr-0094-dolphindb-tiered-auto-cluster.md).)

The automatic tiered-storage check was observed across two consecutive checks on a single-node
DolphinDB 3.00.6 server with a local cold volume: after setRetentionPolicy(db, 960, 0, 168)
alone, the check at 22:48:44 UTC on 2026-12-29 (range 2026.12.12T22 : 2026.12.22T21) moved 240
partitions to the cold volume in one batch, purgeOldPartitions dropped 218 partitions at
22:55:11 UTC, and the next check at 22:27:04 UTC on 2026-12-30 (range 2026.12.13T22 : 2026.12.23T21),
after a server restart at 17:54 UTC, moved 24 partitions; the purge job ran hourly throughout.
(Added to by [DR-0096](dr-0096-dolphindb-tiered-cadence.md).)
