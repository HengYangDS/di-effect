# Proposal: Measure DolphinDB Row, Column and Purpose Grants on Loopback

## Why

DR-0060 lists row, column and purpose grants among the gates that bound the accepted
direction, and leaves the question of whether they are first-slice requirements to the owner as
open question O3. DR-0065, DR-0067 and DR-0073 left the gate unmeasured; DR-0074 measured what
a Postgres DuckLake catalog can enforce and noted that the Iceberg route supplies none either.
The primary warehouse is DolphinDB, whose own access control the gate has not examined. On
2026-12-25 the owner asked to continue the DR-0060 gate measurement. This Change measures what
DolphinDB 3.00.6 natively enforces for column, row and purpose grants on a partitioned DFS
table, and records the results in a decision record.

## What Changes

- Add `docs/decisions/dr-0075-dolphindb-row-column-grants-gate.md` with `decision_id: DR-0075`,
  `decision_status: accepted`, `date: 2026-12-25`, `relations.updates: DR-0060`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It records what DolphinDB 3.00.6 natively enforces for table-level read, sensitive
  column masking and column-scoped sensitive view, row-level function views and purpose grants.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0075 under
  `relations.updated_by` and a "(Added to by DR-0075.)" mark with its link on the passage it
  adds.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0075" and a
  new row records DR-0075 as Accepted on 2026-12-25.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a gate measurement and changes no requirement; it sets
`skip_specs: true`.

## Impact

- `docs/decisions/dr-0075-dolphindb-row-column-grants-gate.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-row-column-grants-gate/` (proposal, design, tasks).
- No package, test or behaviour is changed by this Change. The measurement script and raw
  results stay in the ignored local evidence directory
  `build/evidence/dolphindb-row-column-grants/`.
- Out of scope: the DuckLake catalog side of the same gate (DR-0074); HA stream write rate;
  paid-licence billing; the DolphinDB server on a second host; a physical second host or
  wide-area network; and per-table short-lived credentials, tamper-evident audit and
  multi-engine writes, which are O3 items this probe did not run.
