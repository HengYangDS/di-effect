# Proposal: Measure the DolphinDB S3 Cold Volume Gate Across the VM Bridge

## Why

DR-0081 measured the DolphinDB 3.00.6 community-edition S3 cold volume against MinIO over host
loopback and left a real S3 bucket and a wide-area network unmeasured; DR-0060 lists cross-host
object-storage latency among the gates that bound the accepted direction. On 2026-12-26 the
owner asked to continue the DR-0060 gate measurements and then to run the S3 cold-volume probe
across the VM bridge. The same moto 5.1.18 S3 server can run on host loopback and in the
Parallels macOS guest, so the difference between the two positions is the network path. This
Change records that probe and what it leaves unproved.

## What Changes

- Add `docs/decisions/dr-0084-dolphindb-s3-cold-volume-xhost-gate.md` with
  `decision_id: DR-0084`, `decision_status: accepted`, `date: 2026-12-26`,
  `relations.updates: DR-0060`, and the five sections Context; Decision; Alternatives Rejected;
  Consequences and Boundary; Evidence and Revisit. It records the two moto positions, the
  migration, read-only boundary, cold and hot query latency and the bucket contents in both.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0084 under
  `relations.updated_by` and add a "(Added to by DR-0084.)" passage under Evidence and Revisit.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0084" and a
  new row records DR-0084 as Accepted on 2026-12-26.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a measurement and changes no requirement; it sets `skip_specs: true`.

## Impact

- `docs/decisions/dr-0084-dolphindb-s3-cold-volume-xhost-gate.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-s3-cold-volume-xhost-gate/` (proposal, design, tasks).
- No package, test or behaviour is changed. The probe, configuration, server logs and raw
  results stay in the ignored local evidence directory
  `build/evidence/dolphindb-s3-cold-volume-xhost/`.
- Out of scope: Alibaba Cloud OSS; a real S3 bucket or wide-area network; a DolphinDB server on
  a second host; a physical second host; the automatic hourly check; the HA stream write rate.
