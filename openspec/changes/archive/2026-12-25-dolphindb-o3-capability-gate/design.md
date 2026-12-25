# Design: O3 Answered and the Capability Probe on Loopback

## Context

DR-0060 lists O3 among the questions left to the owner, and DR-0074 and DR-0075 measured the
grant side of it. On 2026-12-26 the owner answered O3 with option 1 (none of the items is a
first-slice hard requirement) and asked to measure the items still unmeasured. `proposal.md`
states why the record changes; DR-0076 records the results. This design carries what the runs
measured and what stays open. No requirement, package or behaviour changes.

DolphinDB ran as 3.00.6 (LINUX_ABI ARM64, build 2026.07.07) in a Docker container on the host
over loopback with the trial licence, dolphindb 3.0.6.4 on Python 3.9.6, with
`enableAuditLog=true` for one container and `enableStructuredAuditLog=true` added for a second.
The lake ran as a throwaway PostgreSQL 17.12 cluster with DuckLake extension 08089b16dc from
DuckDB 2.0.1 on Python. The scripts and raw results are in
`build/evidence/dolphindb-o3-gates/`: `probe_ddb.py` with `probe_ddb_results.json`,
`probe_ddb_structured.py` with `probe_ddb_structured_results.json`, and `probe_lake.py` with
`probe_lake_results.json`.

## Goals / Non-Goals

**Goals.** Record the owner's O3 answer. Measure whether short-lived credentials can be scoped
to one table, whether the audit logs are tamper-evident, and which engines can write the lake
concurrently.

**Non-Goals.** Row, column and purpose grants (DR-0074, DR-0075); HA stream write rate;
paid-licence billing; a second-host DolphinDB; a physical or wide-area second host; and
reopening O3.

## Measured results

| Check                                                       | Result                                                                     |
| ----------------------------------------------------------- | -------------------------------------------------------------------------- |
| DolphinDB ticket from a user with TABLE_READ on pt          | login as that user; pt 4 rows; pt2 refused, NoPrivilege                    |
| DolphinDB ticket argument for a table                       | refused, expects 0~1 argument(s)                                           |
| DolphinDB admin generateUserTicket for another user         | login as that user; own table 4 rows; other refused                        |
| DolphinDB ticket with 4-second life, after 7 s              | authenticateByTicket refused                                               |
| DolphinDB createAccessToken (first in 3.00.6.3)             | not recognised in build 2026.07.07                                         |
| Postgres role VALID UNTIL 10 s ahead, before expiry         | attach and read bars 4 rows, quotes 2 rows                                 |
| same role after 12 s                                        | refused, password authentication failed                                    |
| one reader role, two lake tables                            | bars and quotes both readable; credential scope is the catalog             |
| DolphinDB enableAuditLog=true                               | text DDL and ACL logs; getAuditLog/getAclAuditLog admin only               |
| forged past-dated rows appended to text logs                | returned by getAclAuditLog and getAuditLog as real                         |
| forged row dated in the future                              | skipped by the reader                                                      |
| structured binary audit, appended bytes or one flipped byte | rows unchanged, no error                                                   |
| Postgres audit extensions / log_statement                   | none available / none; logging_collector off                               |
| superuser updates ducklake_snapshot_changes                 | history shows forged text; DuckLake read still 4 rows                      |
| concurrent DuckDB insert and insert                         | both committed, count 6                                                    |
| concurrent DuckDB insert and delete                         | insert aborted, delete committed, count 4                                  |
| DuckDB CLI writer in another process                        | committed alongside the Python transaction, count 6                        |
| other engines on host; DolphinDB lake writer                | spark, trino, presto, clickhouse absent; no Parquet plugin, no lake writer |

## Decisions

- **O3 is answered no.** The owner chose option 1: none of table, column, row or purpose
  grants, per-table short-lived credentials, tamper-evident audit and multi-engine writes is a
  first-slice hard requirement. DuckLake 1.1 with a Postgres catalog stays the default and the
  Iceberg REST route stays the fallback if a requirement changes.
- **Short-lived credentials exist at user or role scope, not at table scope.** DolphinDB
  tickets and Postgres `VALID UNTIL` roles expire, but each carries the whole grant set of its
  user or role; a table restriction is the grant or row-level boundary already measured.
- **Neither audit log is tamper-evident.** DolphinDB's text log accepts forged rows and its
  binary log accepts edits without error; DuckLake's snapshot history can be rewritten by the
  catalog superuser. Audit stays with the minimal audit event (DR-0066).
- **Multi-engine writes are not available.** DuckDB is the only writer to DuckLake on this
  host, and its concurrent writers follow DuckLake's snapshot conflict rules; DolphinDB has
  no writer to the lake.
- **DR-0060 stays accepted.** DR-0076 is added to `updated_by`, the O3 sentence is marked
  answered, and the passage carries its "(Added to by DR-0076.)" mark.

## Risks / Trade-offs

- The probe ran one host on loopback with a trial licence, one partitioned table and one
  plain table; no object storage or multi-node cluster was involved.
- The DolphinDB image is 3.00.6 build 2026.07.07, which lacks `createAccessToken`; the
  documentation describes it as first released in 3.00.6.3, so a later build was not measured.
- The structured audit test changed bytes at one offset and appended bytes; other
  corruptions were not tried.
- Concurrent writer tests used two transactions started with a barrier and one CLI process;
  a long stress run was not done.

## Open questions

The remaining unmeasured gates of DR-0060 are HA stream write rate, paid-licence billing, a
second-host DolphinDB and a physical or wide-area second host.
