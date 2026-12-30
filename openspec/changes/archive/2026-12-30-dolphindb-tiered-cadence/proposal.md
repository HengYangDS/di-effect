# Proposal: Record the DolphinDB Tiered-Storage Check Observed Across Two Consecutive Days

## Why

DR-0090 and DR-0094 each observed one automatic tiered-storage check after
`setRetentionPolicy(db, 960, 0, 168)` alone. Neither showed how often the check runs, how many
partitions one check moves, or whether its purge runs on the same schedule. A single-node
probe with 649 hourly partitions watched two consecutive automatic checks, and the server
log showed the check, the move, the purge and a server restart between them. This Change
records that measurement.

## What Changes

- Add `docs/decisions/dr-0096-dolphindb-tiered-cadence.md` with `decision_id: DR-0096`,
  `decision_status: accepted`, `date: 2026-12-31`, `relations.updates: DR-0060`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0096 under
  `relations.updated_by` and add an "(Added to by DR-0096.)" passage under Evidence and
  Revisit.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0090,
  DR-0094, DR-0096" and a new DR-0096 row sits between DR-0095 and DR-0097.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a measurement and changes no requirement; it sets `skip_specs: true`.

## Impact

- `docs/decisions/dr-0096-dolphindb-tiered-cadence.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-tiered-cadence/` (proposal, design, tasks).
- No package, test or behaviour changes. The probe and its results stay in the ignored local
  evidence directory `build/evidence/dolphindb-cold-volume/`.
- Out of scope: a check slot across a restart longer than one day; an S3 or OSS cold volume;
  an HDD cold volume; a two-node cluster; the deletion of partitions older than the purge
  range's start (the 11-09T00..11-09T21 partitions stayed after the 12-29 purge).
