# Proposal: Measure the DuckLake Catalog Row and Column Grant Boundary on Postgres

## Why

DR-0060 lists the catalog authorization boundary among the gates that bound the accepted
direction, and the gate list still carries row, column and purpose grants as open question O3
for the owner. DR-0067 measured the reader role, statistics and inlining on a Postgres catalog
and stated that row and column grants belong to DR-0066 and O3; DR-0073 left them unmeasured.
The fusion record design names the enforcement points to test: the catalog role with views or
row-level security, and states that row and column level authorization is absent in Iceberg and
Polaris as well. On 2026-12-25 the owner asked to continue the DR-0060 gate measurement. This
Change measures what a Postgres DuckLake catalog can and cannot enforce when Postgres column
privileges, row-level security and a filtered view are applied to its tables, and records the
boundary in a decision record.

## What Changes

- Add `docs/decisions/dr-0074-lake-catalog-grant-boundary.md` with `decision_id: DR-0074`,
  `decision_status: accepted`, `date: 2026-12-25`, `relations.updates: DR-0060`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It records the baseline reader, the column-privilege refusals, the file/partition
  level row filter through row-level security and a view, the statistics leak under that filter,
  the writer behaviour through the view, and what stays with the policy list and gateway
  (DR-0066) and the owner (O3).
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0074 under
  `relations.updated_by` and a "(Added to by DR-0074.)" mark with its link on the passage it
  adds.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0074" and a
  new row records DR-0074 as Accepted on 2026-12-25.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a gate measurement and changes no requirement; it sets
`skip_specs: true`.

## Impact

- `docs/decisions/dr-0074-lake-catalog-grant-boundary.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/lake-catalog-grant-boundary/` (proposal, design, tasks).
- No package, test or behaviour is changed by this Change. The probe and raw results stay in
  the ignored local evidence directory `build/evidence/lake-grant-boundary/`.
- Out of scope: the owner's O3 decision; purpose grants; column masking inside data files; HA
  stream write rate; paid licence billing; a DolphinDB server on a second host.
