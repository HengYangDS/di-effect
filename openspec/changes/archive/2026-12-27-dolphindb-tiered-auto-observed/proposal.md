# Proposal: Record the DolphinDB Tiered-Storage Automatic Check Observed on a Single Node

## Why

DR-0083 did not observe the automatic tiered-storage check on a single-node DolphinDB 3.00.6
server in 80 minutes, DR-0085 did not observe it in a two-node cluster in 80 minutes and
DR-0086 did not observe it in 125 minutes across two hour boundaries. On 2026-12-27 a
25-hour probe on a single-node server with a local cold volume observed the check run on its
own: after `setRetentionPolicy` alone, the server migrated the migration-band partition to
the cold volume and then deleted the deletion-band partition, with no manual call. This
Change records that measurement.

## What Changes

- Add `docs/decisions/dr-0090-dolphindb-tiered-auto-observed.md` with `decision_id:
DR-0090`, `decision_status: accepted`, `date: 2026-12-27`, `relations.updates: DR-0060`,
  and the five sections Context; Decision; Alternatives Rejected; Consequences and
  Boundary; Evidence and Revisit. It records the automatic check's observed run, the
  migration and the deletion.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0090 under
  `relations.updated_by` and add an "(Added to by DR-0090.)" passage under Evidence and
  Revisit.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0090"
  and a new DR-0090 row follows DR-0089.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a measurement and changes no requirement; it sets `skip_specs: true`.

## Impact

- `docs/decisions/dr-0090-dolphindb-tiered-auto-observed.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-tiered-auto-observed/` (proposal, design, tasks).
- No package, test or behaviour changes. The probe and its results stay in the ignored local
  evidence directory `build/evidence/dolphindb-cold-volume/`.
- Out of scope: the two-node cluster run's result (the probe is still running); a real S3 or
  OSS cold volume; an HDD cold volume; a second host; HA stream write rate; paid-licence
  billing; the daily cadence of the check beyond the one run observed.
