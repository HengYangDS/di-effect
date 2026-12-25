# Proposal: Record the O3 Answer and Measure Short-Lived Credentials, Audit and Multi-Engine Writes

## Why

DR-0060 leaves open question O3 to the owner: whether table, column, row or purpose grants,
per-table short-lived credentials, tamper-evident audit and multi-engine writes are first-slice
hard requirements. DR-0074 and DR-0075 measured the grant side; the other three items stayed
unmeasured. On 2026-12-26 the owner answered O3 with option 1, none of the items is a
first-slice hard requirement, asked whether per-table short-lived credentials and multi-engine
writes are unsupported, and told the session to measure the items still unmeasured. This
Change records the answer and measures what DolphinDB 3.00.6 and a DuckLake 1.1 Postgres
catalog supply for short-lived credentials, audit and concurrent writes on loopback.

## What Changes

- Add `docs/decisions/dr-0076-dolphindb-o3-capability-gate.md` with `decision_id: DR-0076`,
  `decision_status: accepted`, `date: 2026-12-26`, `relations.updates: DR-0060`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It records the owner's O3 answer and the measured capabilities.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0076 under
  `relations.updated_by`, mark the O3 sentence in "Left to the owner" as answered with a link
  to DR-0076, and add a "(Added to by DR-0076.)" passage under Evidence and Revisit.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0076" and a
  new row records DR-0076 as Accepted on 2026-12-26.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a decision and a measurement and changes no requirement; it sets
`skip_specs: true`.

## Impact

- `docs/decisions/dr-0076-dolphindb-o3-capability-gate.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-o3-capability-gate/` (proposal, design, tasks).
- No package, test or behaviour is changed by this Change. The measurement scripts and raw
  results stay in the ignored local evidence directory `build/evidence/dolphindb-o3-gates/`.
- Out of scope: HA stream write rate; paid-licence billing; the DolphinDB server on a second
  host; a physical second host or wide-area network; and the row, column and purpose grants
  already measured by DR-0074 and DR-0075.
