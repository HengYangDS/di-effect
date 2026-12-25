# Proposal: Record the Service Window, Reproducibility Horizon and DolphinDB Storage and Query Strategy by Data Category

## Why

DR-0060 leaves to the owner the length of the service window and of the reproducibility
horizon. On 2026-12-26 the owner answered that the service window depends on the data type and
that the reproducibility horizon is permanent, then revised the window after a compression
probe on DolphinDB 3.00.6: tick trades and tick orders stay 10 years in DolphinDB, 3-second
snapshots, minute bars and daily and lower-frequency data stay permanently in DolphinDB, and
the reproducibility horizon is permanent. The owner also stated that production requires HA
and two replicas and asked for the complete storage and query strategy by data category,
including DolphinDB best practices. The owner then questioned the partition strategy against
DolphinDB's per-partition size advice and the columnar storage of wide daily and financial
tables; the record carries the corrected partition strategy. This Change records the owner's
answer and the strategy in a decision record that updates DR-0060.

## What Changes

- Add `docs/decisions/dr-0078-dolphindb-storage-query-strategy.md` with `decision_id: DR-0078`,
  `decision_status: accepted`, `date: 2026-12-26`, `relations.updates: DR-0060`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It records the owner's service window and reproducibility horizon; the storage
  strategy by data category (engine, partition, sort columns, compression, duplicates,
  DolphinDB history, lake); the query strategy; the DolphinDB best practices; the production
  HA and two-replica requirement; the measured compression and query figures; and the capacity
  estimates.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0078 under
  `relations.updated_by`, mark the service window and reproducibility horizon in "Left to the
  owner" as answered with a link to DR-0078, and add a "(Added to by DR-0078.)" passage under
  Evidence and Revisit.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0078" and a
  new row records DR-0078 as Accepted on 2026-12-26.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records an owner decision and a strategy and changes no requirement; it sets
`skip_specs: true`.

## Impact

- `docs/decisions/dr-0078-dolphindb-storage-query-strategy.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-storage-query-strategy/` (proposal, design, tasks).
- No package, test or behaviour is changed by this Change. The compression and query probe and
  its results stay in the ignored local evidence directory
  `build/evidence/dolphindb-compression/`.
- Out of scope: the initial valid-time horizon, the compliance-deletion period and the default
  as-of basis still left to the owner; the paid-licence billing the owner deferred on
  2026-12-26; HA stream write rate; the DolphinDB server on a second host; a physical second
  host or wide-area network.
