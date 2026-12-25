# Design: DolphinDB Row, Column and Purpose Grants Measured on Loopback

## Context

DR-0060 lists row, column and purpose grants among its gates and leaves the first-slice
question to the owner as O3; DR-0074 measured what a Postgres DuckLake catalog can enforce and
this Change measures the DolphinDB side. `proposal.md` states why the record changes; DR-0075
records the results. This design carries what the run measured and what stays open. No
requirement, package or behaviour changes.

The server was DolphinDB 3.00.6 (LINUX_ABI ARM64, build 2026.07.07) in a Docker container on
the host (OrbStack) over loopback with the trial licence and the image's default admin account.
The client was dolphindb 3.0.6.4 on Python 3.9.6. One database `dfs://authz` held a partitioned
table `pt` (tag INT, sym STRING, region STRING, secret STRING, amount DOUBLE) with six rows:
tag 1, 3, 5 in east and 2, 4, 6 in west; secret s1 to s6; amount 1.0 to 6.0. Seven users were
created and granted separately. The script and raw results are in
`build/evidence/dolphindb-row-column-grants/`: `probe.py` and `probe_results.json`.

## Goals / Non-Goals

**Goals.** Measure what DolphinDB 3.00.6 natively enforces for column grants, row grants and
purpose grants: the smallest native grant unit, whether a column can be restricted or masked,
how a row restriction can be expressed, and whether a purpose-scoped grant exists.

**Non-Goals.** The DuckLake catalog side (DR-0074); per-table short-lived credentials,
tamper-evident audit and multi-engine writes; HA stream write rate; paid-licence billing; a
second-host server; a physical or wide-area second host; and answering O3.

## Measured results

| Check                                        | Result                                                        |
| -------------------------------------------- | ------------------------------------------------------------- |
| TABLE_READ only                              | all 6 rows, every column; no row or column filter             |
| sensitive column `secret` with mask, no view | `***` for every row                                           |
| sensitive column `amount` default mask       | NaN for every row                                             |
| filter on the masked column                  | 0 rows match                                                  |
| TABLE_SENSITIVE_VIEW on `pt:secret`          | secret plaintext, amount NaN                                  |
| TABLE_SENSITIVE_VIEW on `pt:amount`          | amount plaintext, secret `***`                                |
| DB_SENSITIVE_VIEW on the database            | both columns plaintext                                        |
| non-admin set sensitive column               | refused, NoPrivilege                                          |
| sensitive column on an in-memory table       | refused, table must be a dfs-based table                      |
| function view with region filter, VIEW_EXEC  | 3 east rows; direct table read refused, NoPrivilege           |
| user without VIEW_EXEC calls the view        | refused, No access to view eastView                           |
| list function views as a normal user         | refused, only administrators or VIEW_OWNER                    |
| TABLE_READ and VIEW_EXEC together            | all 6 rows by direct read; the view restriction does not hold |
| grant to a group                             | effective for its member (6 rows)                             |
| PURPOSE_READ grant token                     | refused, syntax error                                         |

Schema read: `sensitive` is true for `secret` and `amount` after the two calls. The masking
function is server-side and runs for the caller; the user who calls the function view still
sees the masked columns. The documented permission categories are catalog, database, table,
column, Orca and other; there is no purpose category. `setTableSensitiveColumn` was first
released in 3.00.3.

## Decisions

- **The smallest native grant unit is the table.** TABLE_READ returned all six rows and every
  column; the documentation states the minimum granularity of the native permission management
  is the table.
- **Column control is sensitive-column masking with a column-scoped view.** A column marked
  sensitive is masked for users without DB_SENSITIVE_VIEW or TABLE_SENSITIVE_VIEW; a
  column-scoped grant reveals only that column's plaintext. Masking keeps the column readable
  in masked form, and only DFS tables carry the flag.
- **Row control is an administrator-written function view.** No native row-level grant exists;
  VIEW_EXEC on a function view returns the filtered rows while the user lacks TABLE_READ, and
  a user holding both reads every row directly.
- **No purpose-scoped grant exists.** Groups delegate grants; a purpose token is a syntax error
  and purpose stays with the policy list, the query gateway and redaction (DR-0066).
- **DR-0060 stays accepted.** DR-0075 is added to `updated_by` and its mark is placed on the
  passage it adds; O3 stays with the owner.

## Risks / Trade-offs

- The probe ran one table with six rows and seven users on loopback; the mask function was a
  simple constant string, not a format-preserving redaction.
- The probe was run against a freshly started container; interactive runs left users and a
  function view behind before that, so the recorded results come from the fresh run only.
- The trial licence caps nodes at three; none of the checks needed a cluster.

## Open questions

O3 stays the owner's: whether row, column and purpose grants, per-table short-lived
credentials, tamper-evident audit and multi-engine writes are first-slice requirements.
