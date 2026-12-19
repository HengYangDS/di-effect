# Proposal: Evaluate ClickHouse as the Same-Gates Fallback for the OLAP Layer

## Why

DR-0060 made DolphinDB the primary warehouse and compute hub. Its rejected alternatives left
"ClickHouse as the warehouse instead of DolphinDB" unevaluated and named ClickHouse an unevaluated
serving-layer alternative behind the same gates. On 2026-12-19 the owner asked whether ClickHouse
could stand as a fallback for DolphinDB and chose an evaluation of ClickHouse as a same-gates
fallback for the OLAP layer. The Docs Registry fixes a record at acceptance and sends a changed
ruling to a new record, so DR-0061 records the evaluation result, marks the bullet of DR-0060 that
it replaces, and this Change carries the comparison, the gates and the boundary.

## What Changes

- Add `docs/decisions/dr-0061-clickhouse-olap-fallback.md` with `decision_id: DR-0061`,
  `decision_status: accepted`, `date: 2026-12-19`, `relations.updates: DR-0060`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It scopes ClickHouse as the same-gates fallback for the OLAP layer only (long-period
  aggregates and wide daily or financial tables), states what qualifies and what does not, and
  lists the gates that remain unmeasured.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add `updated_by: DR-0061` under
  `relations` and a "(Replaced by DR-0061.)" mark with its link at the end
  of the ClickHouse bullet in Alternatives Rejected.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0061" and a new
  row records DR-0061 as Accepted on 2026-12-19.
- Update the paragraph of `docs/research/dolphindb-evaluation.md` that says no page names
  ClickHouse: it now names DR-0061 and says open question 3 is answered for the OLAP layer only.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records an evaluation and changes no requirement; it sets `skip_specs: true`.

## Impact

- `docs/decisions/dr-0061-clickhouse-olap-fallback.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`,
  `docs/research/dolphindb-evaluation.md`.
- `openspec/changes/clickhouse-olap-fallback-evaluation/` (proposal, design, tasks).
- No package, test or behaviour is changed by this Change.
