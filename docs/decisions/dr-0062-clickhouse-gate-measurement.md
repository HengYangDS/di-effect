---
subject: di-effect:decision:clickhouse-gate-measurement
role: decision
state: canonical
decision_id: DR-0062
decision_status: accepted
date: 2026-12-20
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0061
  updated_by: DR-0063
---

# DR-0062: ClickHouse Fallback Gates Measured on Loopback

## Context

DR-0061 scoped ClickHouse as the same-gates fallback for the OLAP layer and listed six gates, none of them measured. Its Change sequence put the ClickHouse gate Change second. On 2026-12-20 the owner asked to proceed with that step, and the gates that fit one loopback host were run against the open-source ClickHouse server 26.11.24.18 in a local container. This record states what those runs show, what they leave open and what the identity result means for the fallback.

## Decision

**On loopback the open-source server passes the Arrow, query and DuckLake-bridge gates, and its build does not carry server-side JWT authentication.**

- **Arrow speed and fidelity.** In a loopback HTTP ArrowStream run, a one-million-row, eight-column table (59,631,192 bytes of Arrow stream, pyarrow 26.0.1) uploaded in 0.144 to 0.178 seconds and pulled in 0.141 to 0.156 seconds plus 7 to 9 milliseconds of Arrow parse; the server recorded 142 to 174 milliseconds and 214.7 MB peak query memory for the insert, and 136 to 150 milliseconds and 24.3 to 30.1 MB for the pull. Decimal(38, 9) arrived as `decimal128(38, 9)` and round-tripped exactly, including a 38-digit boundary value and `-0.000000001`; DateTime64(6) accepted naive Arrow timestamps and returned the exact values, but the Arrow output schema declared `timestamp[us, tz=UTC]` (the server time zone is UTC), so the naive tag is not preserved on read; a second round trip of the returned table was exact.
- **Query speed and resource use.** On a five-million-row, eight-column MergeTree table ordered by (sym, ts) with 170,641,124 bytes on disk, a full scan grouped by 500 symbols took 13 milliseconds cold and 11 milliseconds warm, reading 127.5 MB at 22.0 MB peak query memory; a one-day range filter took 4 milliseconds cold and 2 milliseconds warm at 10.3 MB; a top-10 by sum over the whole table took 7 milliseconds at 14.4 MB; an index-prefix lookup took 4 milliseconds cold and 3 milliseconds warm at 12.2 MB. Loading the five million rows took 0.44 seconds.
- **DuckLake bridge.** A 200,000-row table exported by ClickHouse to Parquet, written to a DuckLake snapshot by DuckDB 2.0.1 with the ducklake extension, and read back both as Parquet and as an Arrow table through DuckDB, matched at every hop on per-row hashes, row count, exact decimal sum and timestamp bounds; a 38-digit decimal boundary row and a microsecond boundary row survived unchanged. ClickHouse and DuckDB read the Parquet timestamps as UTC instants and the round trip is exact in UTC. Float64 sums differ in their last bits between hops by summation order; per-row hashes are exact. The Parquet path used ClickHouse's `file` table function, the same Parquet reader as the `s3` table function, not an object store.
- **JWT authentication on the open-source build.** The open-source server 26.11.24.18 does not provide the `user_directories` `jwt` authenticator that DR-0061 describes from the Cloud and Private documentation. An HTTP request carrying a Bearer authorization header was refused, the server answering that the Bearer HTTP authorization scheme is not supported; a `jwt_authenticators` entry in `config.d` was merged into the configuration without error, yet `system.user_directories` still listed only `users_xml` and `local_directory`; the server binary carries none of the claim and key strings the authenticator would use (`clickhouse:roles`, `clickhouse:grants`, `provider_url`, `jwks_uri`, `username_claim`, `groups_claim`, `JWT::`); and the JWT page shipped with the same source tag is marked Cloud-only and names custom identity provider JWT as an Enterprise plan feature. The identity gate therefore fails on the open-source edition; role-claim compilation was not measured on any edition.

**What follows for the fallback.** A ClickHouse fallback on the open-source edition cannot use server-side JWT authentication; it needs the commercial edition that carries the authenticator or another identity route outside the server, and the licence billing gate remains open. The Arrow, query and bridge results are loopback figures showing mechanism and order of magnitude, not cross-host latency or HA. DR-0061's ruling stays in force; this record adds the measured gates and changes none of its scope.

## Alternatives Rejected

- **Treating the loopback runs as closure for the route.** Three gates remain unmeasured: cross-host object-storage latency, replication and HA under the OLAP load, and licence billing; the route is admitted only when its gates measure.
- **Treating the JWT configuration entry as proof that the open-source build supports JWT.** The configuration file was merged and accepted, but no JWT user directory was registered, the Bearer scheme stayed unsupported and the binary has none of the authenticator's strings; a silently ignored configuration key is not support.
- **A third ClickHouse bridge beside Parquet and Arrow through DuckDB.** Both paths round-tripped exactly on loopback; the exporter Change chooses one, and this record adds no third. (Added to by [DR-0063](dr-0063-ducklake-bridge-arrow-through-duckdb.md).)

## Consequences and Boundary

DR-0061 is updated in part: the gate sentence under Consequences and Boundary carries "(Added to by DR-0062.)" with its link, and the rest of DR-0061 stays in force. No requirement, package or behaviour changes; the `data-platform` specification still names DolphinDB until the implementing Change lands.

The identity result narrows the fallback on the open-source edition. A ClickHouse fallback that keeps the repository's one OIDC identity needs either the commercial edition that carries JWT authentication or an identity route outside the server; the licence gate measures the former, and no route is chosen here.

Still unmeasured: cross-host object-storage latency through the `s3` table function; replication and HA under the OLAP load with ClickHouse Keeper; licence billing for the edition that carries JWT authentication; and role-claim compilation on any edition.

## Evidence and Revisit

The repository owner asked on 2026-12-20 to continue with DR-0061's second step, the ClickHouse gate Change; the Change `clickhouse-gate-measurement` ran and records the gates. Measured on one host on 2026-12-20 against clickhouse/clickhouse-server:26.11.24.18 (open-source build, Apache 2.0) in a local container over loopback HTTP, with pyarrow 26.0.1, DuckDB 2.0.1 with the ducklake extension, Python 3.14; the scripts and raw result files are in the ignored local evidence directory `build/evidence/clickhouse-gate-measurement/`. The DolphinDB baseline figures are DR-0060's: a one-million-row partition pulled by Arrow in 0.11 seconds, and DuckLake wrote five million rows in 0.66 seconds and read them in 0.035 seconds.

Facts read from the ClickHouse source at tag v26.11.24.18-stable: the JWT page under docs/concepts/features/security/external-authenticators/jwt.mdx carries the Cloud-only badge and the Enterprise plan feature badge; src/Parsers/Access/ParserCreateUserQuery.cpp refuses to create a JWT user; src/Core/ServerSettings.cpp lists `jwt` and `jwt_authenticators` among server configuration keys.

Revisit when a gate reports (cross-host latency, the HA drill, licence billing); when a ClickHouse open-source release carries the JWT authenticator; when the commercial edition and its terms are quoted; or when the exporter Change lands and chooses the DuckLake bridge.
