---
subject: di-effect:decision:ducklake-bridge-arrow-through-duckdb
role: decision
state: canonical
decision_id: DR-0063
decision_status: accepted
date: 2026-12-20
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates:
    - DR-0061
    - DR-0062
---

# DR-0063: Arrow Through DuckDB Is the DuckLake Bridge to ClickHouse

## Context

DR-0061 scoped ClickHouse as the same-gates fallback for the OLAP layer and named two bridges from
DuckLake: the exported Parquet files read through the `s3` table function, or an Arrow export
through DuckDB, the lake's native reader, uploaded to ClickHouse. DR-0062 measured both paths
exactly on loopback against ClickHouse 26.11.24.18 and left the choice to the exporter Change. On
2026-12-20 the Change `lake-export-warmback` took that step under the owner's instruction to
continue DR-0061's sequence, and this record names the bridge it uses.

## Decision

**The DuckLake bridge to ClickHouse is Arrow through DuckDB.** A DuckDB session attached to the
lake catalog reads the chosen snapshot of a table, pinned by the AT clause's VERSION parameter, as
an Arrow table, the warm-back serializes it as an Arrow IPC stream and uploads it to ClickHouse over
HTTP as an INSERT in `ArrowStream` format. The snapshot id stays the lake's cursor and ClickHouse holds no
snapshot-aware view: a warm-back replaces the holder's rows of each partition of that snapshot and
records the partition's high-water mark, and it is idempotent by the high-water mark because
ClickHouse has no general multi-table transaction.

**Why it is chosen.** DuckLake's snapshot pin, delete files, schema versions and multi-file tables
are applied by the lake's own reader; reading Parquet files directly would make the exporter
reimplement them. The Arrow path needs no object-storage credentials in ClickHouse, and the same
Arrow carrier serves warm-back to DolphinDB, which receives pandas because the server refuses a
pyarrow table. DR-0062 measured this path end to end on loopback: one million rows uploaded in
0.144 to 0.178 seconds, `Decimal(38, 9)` exact including a 38-digit boundary value, and
`DateTime64(6)` values exact, with the read-back Arrow schema naming UTC instants.

## Alternatives Rejected

- **Exported Parquet files read through the `s3` table function.** It reads files rather than a
  snapshot, so resolving the snapshot's file list, schema versions and delete files would repeat
  the lake's reader in the exporter; it needs ClickHouse to hold object-storage credentials; and
  its cross-host read path is unmeasured (DR-0062). It stays available if a direct object-store
  path is measured and the exporter host becomes the bottleneck.
- **A native DuckLake reader in ClickHouse.** Issue ClickHouse#103709 is open since 2026-04-29
  with no pull request and no assignee (DR-0061).
- **A third bridge beside the two DR-0061 named.** Both named paths round-tripped exactly on
  loopback; DR-0062 adds no third and this record adds none.

## Consequences and Boundary

DR-0061 is updated in part: its bridge sentence carries "(Added to by DR-0063.)" and the rest of
the record stays in force. DR-0062 is updated in part: the sentence leaving the choice to the
exporter Change carries "(Added to by DR-0063.)"; its measurements, its scope and its open gates
stay as it states them.

The chosen route passes the arrow stream through the warm-back host. Cross-host transfer
bandwidth and latency through that host, replication and HA under the OLAP load, licence billing
for the edition that carries JWT authentication, and role-claim compilation remain unmeasured. No
requirement, package or behaviour of the `data-platform` specification changes by this record; the
Change `lake-export-warmback` implements the bridge and the warm-back, and the delta Changes of
DR-0060's sequence declare the requirements.

## Evidence and Revisit

The repository owner asked to continue DR-0061's sequence on 2026-12-20; the Change
`lake-export-warmback` names the bridge and implements warm-back to either OLAP holder. This
record is decided by the repository owner's direction and the Change's design.

Facts read: DR-0060, DR-0061 and DR-0062 in this directory. Measured in DR-0062 on one host on
2026-12-20 against clickhouse/clickhouse-server:26.11.24.18 over loopback HTTP with pyarrow 26.0.1
and DuckDB 2.0.1: the Arrow upload and pull speed and type fidelity, and the DuckLake round trip
through DuckDB Arrow and through Parquet using the `file` table function, the same Parquet reader
as the `s3` table function.

Revisit when cross-host transfer through the warm-back host becomes the bottleneck; when
ClickHouse#103709 closes or a ClickHouse release adds a DuckLake reader; when the cross-host
object-storage path through the `s3` table function is measured; or when the implementing Changes
name the OLAP holder.
