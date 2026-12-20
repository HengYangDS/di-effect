# Design: ClickHouse Fallback Gates Measured on Loopback

## Context

DR-0061 scoped ClickHouse as the same-gates fallback for the OLAP layer and listed six gates,
none measured. `proposal.md` states why the record changes; `DR-0062` records the results. This
design carries what the runs tested, the figures, the conditions they hold under and the gates
that remain open. The affected capability is `data-platform`; `archive-lake`, `research-lake`,
`research-factors`, `catalog-lineage` and `telemetry` are unaffected.

The runs used the open-source build of `clickhouse/clickhouse-server` at 26.11.24.18 (Apache
2.0) in a local container over loopback HTTP, with pyarrow 26.0.1, DuckDB 2.0.1 with the ducklake
extension, and Python 3.14. The server's time zone is UTC. Scripts and raw results live in the
ignored local evidence directory `build/evidence/clickhouse-gate-measurement/`.

## Goals / Non-Goals

**Goals.** Measure the gates that fit one loopback host: Arrow upload and pull speed with
DECIMAL128 and naive-timestamp fidelity, query speed and resource use on a wide daily table, the
DuckLake bridge with checksums, and whether the open-source server carries the JWT authenticator.

**Non-Goals.** Cross-host object-storage latency; a replication or HA crash drill; licence
billing; choosing the DuckLake bridge or the identity route; changing any requirement or package.

## Measured gates

| Gate                                                        | Result on loopback                                                                                                                                                                                                                                                                                                                                                                       | Evidence                                        |
| ----------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------- |
| Arrow upload and pull speed (1M rows, 8 columns)            | Arrow stream of 59,631,192 bytes; upload 0.144 to 0.178 s (server 142 to 174 ms, 214.7 MB peak query memory); pull 0.141 to 0.156 s plus 7 to 9 ms parse (server 136 to 150 ms, 24.3 to 30.1 MB); three runs each                                                                                                                                                                        | `gate_arrow.py`, `arrow_results.json`           |
| DECIMAL128 and naive timestamps                             | Decimal(38, 9) maps to `decimal128(38, 9)` and round-trips exactly, including 38-digit boundaries and `-0.000000001`; naive DateTime64(6) uploads exactly, and the pull returns `timestamp[us, tz=UTC]`, so the naive tag is not preserved; a second round trip is exact                                                                                                                 | `gate_arrow.py`, `arrow_results.json`           |
| Query speed and resource use (5M rows, 8 columns, 170.6 MB) | Full scan grouped by 500 symbols: 13 ms cold, 11 ms warm, 22.0 MB peak, 127.5 MB read; one-day range filter: 4 ms cold, 2 ms warm, 10.3 MB; top-10 by sum: 7 ms, 14.4 MB; index-prefix lookup: 4 ms cold, 3 ms warm, 12.2 MB; load of the 5M rows: 0.44 s                                                                                                                                | `gate_query.py`, `query_results.json`           |
| DuckLake bridge (200,000 rows)                              | Parquet export to DuckLake snapshot, then Parquet and Arrow through DuckDB back to ClickHouse: every hop matches on per-row hashes, row count, exact decimal sum and timestamp bounds; 38-digit decimal and microsecond boundary rows exact; float sums differ in the last bits by summation order. Parquet used the `file` table function, the same reader as `s3`, not an object store | `gate_ducklake.py`, `ducklake_results.json`     |
| JWT authentication on the open-source build                 | Not available: `Bearer` rejected as an unsupported HTTP scheme; a `jwt_authenticators` config entry merged without error but `system.user_directories` still listed only `users_xml` and `local_directory`; the binary has none of the authenticator's claim and key strings; the JWT page at the same tag is Cloud-only and Enterprise plan                                             | container probe; source tag v26.11.24.18-stable |
| Cross-host object-storage latency                           | not measured                                                                                                                                                                                                                                                                                                                                                                             | needs a run across hosts                        |
| Replication and HA under OLAP load                          | not measured                                                                                                                                                                                                                                                                                                                                                                             | needs a node crash drill with Keeper            |
| Licence billing for the edition that carries JWT            | not measured                                                                                                                                                                                                                                                                                                                                                                             | needs the vendor's quote                        |

## Decisions

- **Record the measured gates in DR-0062.** DR-0061 stays accepted and gains `updated_by: DR-0062`
  with marks after the gate sentences that DR-0062 adds to.
- **The identity gate fails on the open-source edition.** A ClickHouse fallback that keeps the
  repository's one OIDC identity needs the commercial edition that carries the JWT authenticator
  or an identity route outside the server; no route or edition is chosen here.
- **Both bridge paths work on loopback, and the exporter Change still chooses one.** Parquet read
  through the `file` table function and Arrow through DuckDB both round-trip exactly; the record
  adds no third path.

## Risks / Trade-offs

- **Loopback figures are mechanism and order of magnitude.** One container on one host, data on
  the same disk; the query figures see an in-memory container and are not cross-host latency.
- **Naive timestamps return tagged UTC.** A reader that keeps the tag turns naive stamps into
  UTC instants; a reader that renders in a local zone can shift them. The repository's Arrow
  path must strip the tag or treat the column as UTC deliberately.
- **Float sums are order-dependent.** The checksums compare per-row hashes, row count, exact
  decimal sums and timestamp bounds; Float64 sums vary in their last bits between hops.
- **The JWT finding is bounded to one build.** Cloud, Private and Enterprise builds were not
  tested, and the configuration key names of an authenticator were not known to test beyond the
  merged entry; the binary strings, the unchanged user directories and the rejected Bearer
  scheme together decide the result for 26.11.24.18.
- **Object storage was not exercised.** The Parquet bridge used a local file; credentials,
  endpoint and latency of `s3` are part of the cross-host gate.

## Change sequence

| Step | Change                                | Lands                                                                         |
| ---- | ------------------------------------- | ----------------------------------------------------------------------------- |
| 1    | `clickhouse-olap-fallback-evaluation` | DR-0061 and the mark on DR-0060                                               |
| 2    | `clickhouse-gate-measurement` (this)  | DR-0062, the marks on DR-0061 and the index rows                              |
| 3    | The exporter Change                   | names the DuckLake bridge it uses; covers warm-back to either OLAP holder     |
| 4    | The `data-platform` delta Change      | names the OLAP holder after the gates; DolphinDB stays the primary until then |

A later gate Change or vendor engagement covers cross-host latency, the HA drill and licence
billing.

## Verification

- This Change sets `skip_specs: true` in `.openspec.yaml` because it records measurements and
  changes no requirement; `openspec validate --all --strict --json` passes with no delta spec.
- The record form is checked by the repository's documentation checks: five sections in order,
  the front matter keys in order, `updates` on DR-0062 and `updated_by` on DR-0061, one mark on
  each amended sentence with its link, and the index rows in `docs/decisions/README.md`.
- `ethos lane format --check` passes on the changed Markdown files.
