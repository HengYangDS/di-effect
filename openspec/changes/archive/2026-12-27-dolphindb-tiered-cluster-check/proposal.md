# Proposal: Record the DolphinDB Tiered-Storage Automatic Check in Cluster Mode

## Why

DR-0083 recorded that the automatic tiered-storage check was not observed on a single-node
DolphinDB 3.00.6 server for 80 minutes and noted that the documentation describes tiered
storage as a cluster-mode feature, so the single-node result leaves the cluster-mode case
open. On 2026-12-27 the owner said to continue advancing the DR-0060 gate measurements. A
two-node cluster (controller, agent, one data node) fits the community licence's three-node
cap and can be measured on this host. This Change records that measurement.

## What Changes

- Add `docs/decisions/dr-0085-dolphindb-tiered-cluster-check.md` with `decision_id: DR-0085`,
  `decision_status: accepted`, `date: 2026-12-27`, `relations.updates: DR-0060`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It records that the automatic check was not observed in cluster mode in 80 minutes.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0085 under
  `relations.updated_by` and add an "(Added to by DR-0085.)" passage under Evidence and
  Revisit.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0085" and
  a new DR-0085 row follows DR-0084.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a measurement and changes no requirement; it sets `skip_specs: true`.

## Impact

- `docs/decisions/dr-0085-dolphindb-tiered-cluster-check.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-tiered-cluster-check/` (proposal, design, tasks).
- No package, test or behaviour changes. The probe and its results stay in the ignored local
  evidence directory `build/evidence/dolphindb-cold-volume/`.
- Out of scope: a longer wait or a daily schedule; a real S3 bucket or wide-area network; the
  OSS cold volume; a cold volume on an HDD; a DolphinDB server on a second host; HA stream
  write rate; paid-licence billing.
