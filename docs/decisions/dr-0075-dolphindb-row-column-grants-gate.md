---
subject: di-effect:decision:dolphindb-row-column-grants-gate
role: decision
state: canonical
decision_id: DR-0075
decision_status: accepted
date: 2026-12-25
relations:
  current_owner: ../../openspec/specs/data-platform/spec.md
  updates: DR-0060
---

# DR-0075: DolphinDB Row, Column and Purpose Grants Measured on Loopback

## Context

DR-0060 lists row, column and purpose grants among the gates that bound the accepted
direction, and leaves to the owner as open question O3 whether row, column and purpose-level
authorization, per-table short-lived credentials, tamper-evident audit and multi-engine writes
are first-slice requirements. DR-0065, DR-0067 and DR-0073 left the gate unmeasured. DR-0074
measured what a Postgres DuckLake catalog can enforce on the lake side and noted that the
Iceberg route supplies none either. The primary warehouse is DolphinDB, and the gate had not
examined DolphinDB's own access control. On 2026-12-25 the owner asked to continue the DR-0060
gate measurement. This record states what DolphinDB 3.00.6 natively enforces for column, row
and purpose grants on a partitioned DFS table.

## Decision

**On DolphinDB 3.00.6 the smallest native grant unit is the table; column control exists only
as sensitive-column masking with a column-scoped TABLE_SENSITIVE_VIEW; row control exists only
as an administrator-written function view granted VIEW_EXEC; and no purpose-scoped grant type
exists.**

- **Setup.** DolphinDB 3.00.6 (LINUX_ABI ARM64, build 2026.07.07) in a Docker container on the
  host over loopback with the trial licence and the image's default admin account; the client
  was dolphindb 3.0.6.4 on Python 3.9.6. One database `dfs://authz` held a partitioned table
  `pt` (tag INT, sym STRING, region STRING, secret STRING, amount DOUBLE) with six rows: tag
  1, 3 and 5 in east, tag 2, 4 and 6 in west, secret s1 to s6, amount 1.0 to 6.0. Seven users
  were created and granted separately.
- **Table read is the native granularity.** A user with TABLE_READ on the table read all six
  rows and every column with no row filter and no column filter; the documentation states that
  the minimum granularity of the native permission management is the table.
- **Sensitive columns give column-level masking.** `setTableSensitiveColumn` (first released
  in 3.00.3) marked `secret` sensitive with a masking function that returns `***` and `amount`
  sensitive with the default mask; the schema then showed the sensitive flag true on both
  columns. A user with TABLE_READ only saw `***` for secret and NaN for amount, and a filter
  on the masked secret column matched no row. The mask runs server-side for the caller; the
  table creator and administrators see plaintext. Only DFS tables can carry a sensitive
  column: an in-memory table was refused with "table must be a dfs-based table".
- **Column-scoped sensitive view is precise.** TABLE_SENSITIVE_VIEW granted on
  `dfs://authz/pt:secret` let that user read secret as plaintext while amount stayed NaN; the
  same grant on `dfs://authz/pt:amount` gave plaintext for amount while secret stayed `***`.
  DB_SENSITIVE_VIEW on the database let its holder read both columns as plaintext. A non-admin
  calling `setTableSensitiveColumn` was refused with "Not granted to set table sensitive
  column on database dfs://authz".
- **Row control is a function view, not a grant type.** No native row-level grant exists. An
  administrator defined `eastView` as a function selecting the table where region is east,
  added it with `addFunctionView` and granted VIEW_EXEC to a user without TABLE_READ. That
  user called the view and received the three east rows (secret `***`, amount NaN), could
  also select from the view, and was refused a direct read with "Not granted to read table
  dfs://authz/pt". A user without VIEW_EXEC was refused with "No access to view eastView".
  Listing function views requires an administrator or VIEW_OWNER. A user holding both
  TABLE_READ and VIEW_EXEC read all six rows directly, so the row restriction holds only
  while the user has no table grant.
- **Groups delegate; purpose does not exist.** A grant to a group was effective for its
  member. No purpose-scoped grant type exists: the documented permission categories are
  catalog, database, table, column, Orca and other, and a grant naming a PURPOSE_READ token
  was refused with a syntax error "Cannot recognize the token PURPOSE_READ".

**What follows for the accepted direction.** DolphinDB gives a table-level ACL, a column-level
control by masking sensitive columns with a column-scoped sensitive view, and no native row
filter: a row restriction needs an administrator-written function view that holds only for
users without a table grant. Purpose grants have no native carrier and stay with the policy
list, the query gateway and redaction (DR-0066). With DR-0074 the gate now has what the
primary warehouse and the lake catalog can each enforce; O3 remains the owner's decision and
this record does not answer it.

## Alternatives Rejected

- **Treating TABLE_READ as a column or row control.** TABLE_READ returned the whole table; the
  smallest native grant unit is the table.
- **Treating sensitive columns as a column grant on reading.** A sensitive column is masked
  rather than refused, the mask is an administrator-written function, and only DFS tables
  carry the flag.
- **Treating the function view as a row-level ACL.** It is administrator-written code held by
  VIEW_EXEC, and a user who also has TABLE_READ reads every row directly.
- **Reading groups or roles as purpose grants.** Groups delegate table grants; no grant is
  keyed on a purpose, and a purpose token is a syntax error.
- **Reading this measurement as the answer to O3.** It records what DolphinDB enforces;
  whether row, column and purpose grants are first-slice requirements stays with the owner.

## Consequences and Boundary

DR-0060 is updated in part: `relations.updated_by` lists DR-0061, DR-0065, DR-0067, DR-0068,
DR-0069, DR-0070, DR-0071, DR-0072, DR-0073, DR-0074 and DR-0075, and the passage DR-0075 adds
under Evidence and Revisit carries "(Added to by DR-0075.)" with its link; the rest of DR-0060
stays in force. No requirement, package or behaviour changes; the specifications keep DR-0060's
direction.

Still unmeasured: HA stream write rate; licence billing for a paid edition; the DolphinDB
server on a second host; a physical second host or wide-area network; and per-table
short-lived credentials, tamper-evident audit and multi-engine writes, which are O3 items and
stayed out of this probe.

## Evidence and Revisit

The repository owner asked on 2026-12-25 to continue the DR-0060 gate measurement, and the
Change `dolphindb-row-column-grants-gate` ran and records the measurement. Measured on one
host on 2026-12-25 against DolphinDB 3.00.6 (LINUX_ABI ARM64, build 2026.07.07) in a Docker
container over loopback with the trial licence, dolphindb 3.0.6.4 and Python 3.9.6. The
script and raw results are in the ignored local evidence directory
`build/evidence/dolphindb-row-column-grants/`: `probe.py` and `probe_results.json`.
Documentation read: the DolphinDB user permission management page at 3.00.6 (permission
categories and the sensitive column section), the `setTableSensitiveColumn` function page
(first released 3.00.3) and the non-standard permission management tutorial (function views).

Revisit when a gate reports (HA stream write rate, paid licence billing, a second-host
server); when a DolphinDB 3.x release changes sensitive columns, function views or adds row or
purpose grants; or when the owner answers O3.
