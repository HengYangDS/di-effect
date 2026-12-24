# Proposal: Measure the DuckLake Catalog Scale Beyond 5000 Tables and 10000 Snapshots

## Why

DR-0060 lists the snapshot-scale measurement on its measuring list, and its evidence sentence
records "not yet measured: behaviour beyond 5000 tables and 10000 snapshots". DR-0065 and
DR-0067 recorded the other loopback gates and left the scale gate open. On 2026-12-25 the owner
asked to continue the DR-0060 gate measurement. This Change runs the scale gate to 10,000
tables and 50,000 snapshots on a local PostgreSQL catalog from DuckDB 2.0.1 and records the
results in a decision record.

## What Changes

- Add `docs/decisions/dr-0068-lake-scale-gate.md` with `decision_id: DR-0068`,
  `decision_status: accepted`, `date: 2026-12-25`, `relations.updates: DR-0060`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It records the commit latency at 1,000, 5,000 and 10,000 tables and at 2,000 to
  50,000 snapshots, the catalog size growth, the scan and point read times and what stays
  extrapolated or unmeasured.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0068 under
  `relations.updated_by` and a "(Added to by DR-0068.)" mark with its link on the passage it
  adds.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0068" and a
  new row records DR-0068 as Accepted on 2026-12-25.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a gate measurement and changes no requirement; it sets
`skip_specs: true`.

## Impact

- `docs/decisions/dr-0068-lake-scale-gate.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/lake-scale-gate/` (proposal, design, tasks).
- No package, test or behaviour is changed by this Change. The measurement script and raw
  results stay in the ignored local evidence directory `build/evidence/lake-scale-gate/`.
- Out of scope: the 1,000,000-snapshot point (extrapolated only here), cross-host object-storage
  latency, Arrow beyond loopback, object-storage prefix isolation, row and column grants,
  HA stream write rate and paid-licence billing.
