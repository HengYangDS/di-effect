# Proposal: Record the Owner's Answers to the Pending DolphinDB Confirmation Items

## Why

DR-0060 and the records that followed it left a list of items to the owner: the DolphinDB
licence and HA billing, the initial valid-time horizon, the compliance-deletion period, the
default as-of basis, the Kubernetes boundary and data volume, production orchestration,
on-call, approval interfaces and proof scope, the identity provider, multi-team isolation and
sensitive data, the proof budget and agent query scope, the ClickHouse full replacement stack,
the resources for the unproven items, the HASH column of DR-0078 and the warm-back path. On
2026-12-26 the owner answered these items in a dedicated session; the resources exist and are
deferred to later. This Change records the
answers in DR-0082 and marks the affected records as updated in part.

## What Changes

- Add `docs/decisions/dr-0082-dolphindb-owner-answers.md` with `decision_id: DR-0082`,
  `decision_status: accepted`, `date: 2026-12-26` and the five sections Context; Decision;
  Alternatives Rejected; Consequences and Boundary; Evidence and Revisit.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0082 to
  `relations.updated_by`, mark the answered items in the "Left to the owner" passage and add a
  "(Added to by DR-0082.)" passage under Evidence and Revisit.
- Update `docs/decisions/dr-0059-dolphindb-ducklake-fusion.md`, `dr-0064-clickhouse-primary-warehouse-candidate.md`,
  `dr-0078-dolphindb-storage-query-strategy.md`, `dr-0080-dolphindb-ha-stream-and-unproven-items.md`
  and `dr-0081-dolphindb-s3-cold-volume-gate.md`: add DR-0082 under `relations.updated_by` and
  a "(Added to by DR-0082.)" passage.
- Update `docs/decisions/README.md` with the DR-0082 row and the "updated by DR-0082" status of
  the updated records.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records owner decisions and changes no requirement; it sets
`skip_specs: true`.

## Impact

Documentation only: one new decision record, six updated decision records and the decision
index. No package, requirement or behaviour changes.
