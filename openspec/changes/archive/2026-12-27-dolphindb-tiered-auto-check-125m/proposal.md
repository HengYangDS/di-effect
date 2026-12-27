# Proposal: Record the 125-Minute Cluster Run of the DolphinDB Automatic Tiered-Storage Check

## Why

DR-0085 recorded the automatic tiered-storage check not observed in 80 minutes on a two-node
DolphinDB 3.00.6 cluster. A second lane ran the same probe at the same time for 125 minutes,
crossing two UTC hour boundaries, and also read the scheduled-job list on the controller and
the data node. On 2026-12-27 the owner asked to record that run as DR-0086. This Change adds
the record and updates DR-0060 and the decision index.

## What Changes

- Add `docs/decisions/dr-0086-dolphindb-tiered-auto-check-125m.md` with
  `decision_id: DR-0086`, `decision_status: accepted`, `date: 2026-12-27`,
  `relations.updates: DR-0060`, and the five sections Context; Decision; Alternatives Rejected;
  Consequences and Boundary; Evidence and Revisit.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0086 under
  `relations.updated_by` and add a "(Added to by DR-0086.)" passage under Evidence and Revisit.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0086", a
  new row records DR-0086 as Accepted on 2026-12-27, and the index stays within its nonblank
  line ceiling.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a measurement and changes no requirement; it sets `skip_specs: true`.

## Impact

- `docs/decisions/dr-0086-dolphindb-tiered-auto-check-125m.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-tiered-auto-check-125m/` (proposal, design, tasks).
- No package, test or behaviour is changed. The probe, configuration, server logs and raw
  results stay in the ignored local evidence directory
  `build/evidence/dolphindb-tiered-auto-cluster/`.
- Out of scope: a wait past a daily boundary; an S3 cold volume in cluster mode; a cold volume
  on HDD, OSS or a real S3 bucket; a DolphinDB server on a second host.
