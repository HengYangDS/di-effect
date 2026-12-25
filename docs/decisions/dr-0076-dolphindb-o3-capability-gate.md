---
subject: di-effect:decision:dolphindb-o3-capability-gate
role: decision
state: canonical
decision_id: DR-0076
decision_status: accepted
date: 2026-12-26
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
  updated_by: [DR-0077]
---

# DR-0076: O3 Answered and Short-Lived Credentials, Audit and Multi-Engine Writes Measured

## Context

DR-0060 leaves open question O3 to the owner: whether table, column, row or purpose grants,
per-table short-lived credentials, tamper-evident audit and multi-engine writes are first-slice
hard requirements. DR-0074 measured the lake catalog's grant boundary and DR-0075 measured
DolphinDB's grants; per-table short-lived credentials, tamper-evident audit and multi-engine
writes stayed unmeasured. On 2026-12-26 the owner answered O3 with option 1: none of the items
is a first-slice hard requirement. The owner then asked whether per-table short-lived
credentials and multi-engine writes are unsupported, and told the session to measure the items
still unmeasured. This record states the owner's answer and what DolphinDB 3.00.6 and a
DuckLake 1.1 Postgres catalog supply for the three items.

## Decision

**O3 is answered: none of table, column, row or purpose grants, per-table short-lived
credentials, tamper-evident audit and multi-engine writes is a first-slice hard requirement.
On loopback DolphinDB 3.00.6 and the DuckLake Postgres catalog both offer short-lived
user-level login credentials but no per-table credential; neither has a tamper-evident audit
log; DuckLake admits concurrent DuckDB writers, and DolphinDB has no writer to the lake.**

- **Short-lived credentials, DolphinDB.** `getAuthenticatedUserTicket(expire)` (first released
  in 3.00.3) issued a ticket with a 60-second life to a user granted TABLE_READ on
  `dfs://cred/pt` only. A guest session logged in with `authenticateByTicket(ticket)` as that
  user, read `pt` (4 rows) and was refused `pt2` with "Not granted to read table
  dfs://cred/pt2". An administrator's `generateUserTicket(userName, expire)` did the same for
  another user. A ticket with a 4-second life was refused after 7 seconds. The ticket takes
  only an expiry: a second argument naming a table is a syntax error ("expects 0~1
  argument(s)"), so a ticket is scoped to the user and carries the user's full grant set.
  `createAccessToken` (documented as first released in 3.00.6.3, with an optional expiry and
  user scope) was not recognised by this 3.00.6 build (2026.07.07).
- **Short-lived credentials, DuckLake on Postgres.** A Postgres 17.12 role created with
  VALID UNTIL 10 seconds ahead logged in through DuckDB and read both lake tables (bars 4
  rows, quotes 2 rows); after 12 seconds the attach was refused with "password authentication
  failed for user lake_short". The credential is a Postgres role: one role read both tables,
  the credential's scope is the catalog, and no per-table credential exists. The DuckLake FAQ
  states that authentication relies on the catalog database and vended credentials are not
  part of the format; the reader also read a data file on local disk by path.
- **Tamper-evident audit, DolphinDB.** With `enableAuditLog=true` the server wrote a text DDL
  log (`local8848_audit.log`: CREATE_DB, CREATE_PARTITIONED_TABLE, APPEND) and an ACL log
  (`local8848_aclAudit.log`: newConnection, login, closeConnection, createUser, grant);
  `getAuditLog` and `getAclAuditLog` were refused to a normal user ("Only administrators can
  execute function [getAuditLog]"). Appending forged past-dated rows to both text logs made
  `getAclAuditLog` and `getAuditLog` return them as real rows (a grant to u_ticket and a
  DropTable); a forged row dated in the future was skipped. With `enableStructuredAuditLog=true`
  the binary `.audit` files were read by the same functions; appending garbage bytes or
  flipping one byte left the rows unchanged and raised no error. Neither form is
  tamper-evident.
- **Tamper-evident audit, DuckLake on Postgres.** No audit extension is available to the
  catalog (no row matching audit in `pg_available_extensions`), `log_statement` is none and
  `logging_collector` is off. The catalog superuser updated a `ducklake_snapshot_changes` row
  to "forged by catalog superuser"; the history then showed the forged text and a DuckLake
  read still returned 4 rows. The snapshot history is not tamper-evident.
- **Multi-engine writes.** Two concurrent DuckDB transactions inserting into `lake.bars` both
  committed (count 6); a concurrent insert and delete on the same table let the delete commit
  and aborted the insert with "Failed to commit DuckLake transaction" (count 4); the DuckDB
  2.0.1 CLI writing in another process while a Python transaction was open also committed
  (count 6). DuckLake detects conflicts by the `snapshot_id` primary key and retries
  non-logical conflicts. Only DuckDB writes the lake here: spark-submit, trino, presto and
  clickhouse-client are absent, and the DolphinDB 3.00.6 image has no Parquet plugin
  (`loadPlugin("parquet")` refused, plugins directory holds only zip) and no DuckLake or
  Iceberg writer.

**What follows for the accepted direction.** O3's answer keeps DuckLake 1.1 with a Postgres
catalog as the default (design C1): the lake has one writer family today, a short-lived
credential is a user or role credential and not a per-table one, and audit is an application
record. Per-table credentials and tamper-evident audit stay with the policy list, the query
gateway, the controlled writer and the minimal audit event (DR-0066). If the owner later makes
any O3 item a hard requirement, the Iceberg REST route returns to the PoC first.

## Alternatives Rejected

- **Treating a DolphinDB ticket as a per-table credential.** The ticket takes only an expiry
  and carries the user's whole grant set.
- **Treating a Postgres VALID UNTIL role as a per-table credential.** The role is a catalog
  credential; per-table restriction is the row-level boundary DR-0074 measured, whose
  statistics tables still show hidden partitions.
- **Treating the DolphinDB audit log as tamper-evident.** Forged text rows are returned as
  real, binary edits are not detected, and only administrators can read it.
- **Treating DuckLake snapshot history as tamper-evident audit.** The catalog superuser can
  rewrite it without detection.
- **Treating concurrent DuckDB writers as multi-engine writes.** Only the DuckDB DuckLake
  extension writes the lake on this host, and DolphinDB has no writer to it.

## Consequences and Boundary

DR-0060 is updated in part: `relations.updated_by` lists DR-0061, DR-0065, DR-0067, DR-0068,
DR-0069, DR-0070, DR-0071, DR-0072, DR-0073, DR-0074, DR-0075 and DR-0076; its "Left to the
owner" sentence marks O3 as answered by this record; and the passage DR-0076 adds under
Evidence and Revisit carries "(Added to by DR-0076.)" with its link. The rest of DR-0060 stays
in force. No requirement, package or behaviour changes; the specifications keep DR-0060's
direction.

Still unmeasured: HA stream write rate; licence billing for a paid edition; the DolphinDB
server on a second host; and a physical second host or wide-area network.

## Evidence and Revisit

The owner answered O3 on 2026-12-26 (04:26 CST) with option 1 of the question put to them:
none of table, column, row or purpose grants, per-table short-lived credentials,
tamper-evident audit and multi-engine writes is a first-slice hard requirement. The Change
`dolphindb-o3-capability-gate` ran the measurements. Measured on one host on 2026-12-25 and
2026-12-26 (server time) against DolphinDB 3.00.6 (LINUX_ABI ARM64, build 2026.07.07) in a
Docker container over loopback with the trial licence, dolphindb 3.0.6.4 on Python 3.9.6, and
against a PostgreSQL 17.12 catalog from DuckDB 2.0.1 with DuckLake extension 08089b16dc. The
scripts and raw results are in the ignored local evidence directory
`build/evidence/dolphindb-o3-gates/`: `probe_ddb.py` and `probe_ddb_results.json`,
`probe_ddb_structured.py` and `probe_ddb_structured_results.json`, `probe_lake.py` and
`probe_lake_results.json`. Documentation read: the DolphinDB `getAuthenticatedUserTicket`,
`generateUserTicket`, `authenticateByTicket` and `createAccessToken` function pages, the
DolphinDB configuration reference audit log section, and the DuckLake FAQ and conflict
resolution pages.

On DolphinDB v3.00.6.4 (build 2026.10.20, x86_64 under emulation) `createAccessToken` was
available: a persistent, revocable token with an optional expiry, still scoped to a user and
not to a table; the free community licence showed maxNodes 3, two cores and 8 GB per node and
no commercial modules. (Added to by [DR-0077](dr-0077-dolphindb-token-and-licence-followup.md).)

Revisit when the owner changes the O3 answer; when a DolphinDB 3.x release adds access tokens,
per-table credentials, tamper-evident audit or a lake writer; when DuckLake or the Postgres
catalog adds per-table credentials or audit; or when another DR-0060 gate reports.
