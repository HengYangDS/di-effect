# Proposal: Record the DolphinDB Tiered-Storage Automatic Check Observed on a Two-Node Cluster

## Why

DR-0085 and DR-0086 did not observe the automatic tiered-storage check in a two-node
DolphinDB 3.00.6 cluster in 80 and 125 minutes; DR-0090 observed it on a single node after
the 25-hour probe. The same 25-hour probe on a two-node cluster with a local cold volume
observed the check run on its own: after `setRetentionPolicy` alone, the cluster migrated
the migration-band partition to the cold volume and then deleted the deletion-band
partition, with no manual call. This Change records that measurement.

## What Changes

- Add `docs/decisions/dr-0094-dolphindb-tiered-auto-cluster.md` with `decision_id: DR-0094`,
  `decision_status: accepted`, `date: 2026-12-28`, `relations.updates: DR-0060`, and the
  five sections Context; Decision; Alternatives Rejected; Consequences and Boundary;
  Evidence and Revisit. It records the automatic check's observed run on the two-node
  cluster, the migration and the deletion.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0094 under
  `relations.updated_by` and add an "(Added to by DR-0094.)" passage under Evidence and
  Revisit.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0090,
  DR-0094" and a new DR-0094 row follows DR-0093.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a measurement and changes no requirement; it sets `skip_specs: true`.

## Impact

- `docs/decisions/dr-0094-dolphindb-tiered-auto-cluster.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-tiered-auto-cluster/` (proposal, design, tasks).
- No package, test or behaviour changes. The probe and its results stay in the ignored local
  evidence directory `build/evidence/dolphindb-cold-volume/`.
- Out of scope: a real S3 or OSS cold volume; an HDD cold volume; a second host; HA stream
  write rate; paid-licence billing; the daily cadence of the check beyond the run observed.
