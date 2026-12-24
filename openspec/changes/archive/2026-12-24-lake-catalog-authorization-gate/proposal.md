# Proposal: Measure the DuckLake Catalog Authorization Boundary on Postgres

## Why

DR-0060 accepted DolphinDB as the primary warehouse and compute hub with its gates unmeasured;
one of those gates is the catalog authorization boundary. DR-0065 recorded the gates that fit
one loopback host and left the catalog authorization boundary unmeasured. The fusion record
design (T5') measured that boundary on a DuckDB file catalog only and left the Postgres reader
role untested. On 2026-12-24 the owner asked to continue the DR-0060 gate measurement. This
Change runs the boundary against a PostgreSQL 17.12 catalog from DuckDB 2.0.1 and records the
results in a decision record; the storage-side prefix isolation and the other open gates stay
open.

## What Changes

- Add `docs/decisions/dr-0067-lake-catalog-authorization-gate.md` with `decision_id: DR-0067`,
  `decision_status: accepted`, `date: 2026-12-24`, `relations.updates: DR-0060`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It records the reader-role result, the inlining finding, the statistics and
  `skip_stats_columns` results, the data-path finding and what stays open.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0067 under
  `relations.updated_by` and a "(Added to by DR-0067.)" mark with its link on the passage it adds.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0067" and a
  new row records DR-0067 as Accepted on 2026-12-24.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a gate measurement and changes no requirement; it sets
`skip_specs: true`.

## Impact

- `docs/decisions/dr-0067-lake-catalog-authorization-gate.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/lake-catalog-authorization-gate/` (proposal, design, tasks).
- No package, test or behaviour is changed by this Change. The probe script and raw results stay
  in the ignored local evidence directory `build/evidence/lake-catalog-authorization-gate/`.
- Out of scope: storage-side prefix isolation on object storage (MinIO or S3), row and column
  grants, audit, the other DR-0060 gates (HA stream write rate, paid licence billing, cross-host
  latency, Arrow beyond loopback, scale beyond 5000 tables and 10000 snapshots).
