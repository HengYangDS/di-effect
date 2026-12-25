# Proposal: Measure the DuckLake Catalog Scale at One Million Snapshots

## Why

DR-0068 measured the DuckLake catalog at 10,000 tables and 50,000 snapshots and left the
1,000,000-snapshot point extrapolated: at the 4.2 ms overall median it is about 70 minutes of
commit time and about 0.9 GB of catalog. DR-0060's measuring list names the snapshot-scale
measurement, and the owner asked on 2026-12-25 to continue the DR-0060 gate measurement. This
Change runs that point on a local PostgreSQL catalog from DuckDB 2.0.1 and records the results
in a decision record.

## What Changes

- Add `docs/decisions/dr-0069-lake-million-snapshots.md` with `decision_id: DR-0069`,
  `decision_status: accepted`, `date: 2026-12-25`, `relations.updates: DR-0060`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It records the commit latency window, fresh attach, full scan, point read, catalog
  size and data directory size at 100,000, 250,000, 500,000, 750,000 and 1,000,000 snapshots,
  and what stays unmeasured.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0069 under
  `relations.updated_by` and a "(Added to by DR-0069.)" mark with its link on the passage it
  adds.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0069" and a
  new row records DR-0069 as Accepted on 2026-12-25.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a gate measurement and changes no requirement; it sets
`skip_specs: true`.

## Impact

- `docs/decisions/dr-0069-lake-million-snapshots.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/lake-million-snapshots/` (proposal, design, tasks).
- No package, test or behaviour is changed by this Change. The measurement script and raw
  results stay in the ignored local evidence directory
  `build/evidence/lake-million-snapshots/`.
- Out of scope: cross-host object-storage latency, Arrow beyond loopback, object-storage prefix
  isolation, row and column grants, HA stream write rate and paid-licence billing.
