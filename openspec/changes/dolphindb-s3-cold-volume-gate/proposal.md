# Proposal: Measure the DolphinDB S3 Cold Volume (Tiered Storage) Gate on MinIO

## Why

DR-0079 measured the tiered-storage cold volume as a local directory; DR-0080 recorded that
the tiered-storage page accepts an `s3://` path with the AWS plugin and that the OSS cold
volume and the S3 cold-volume read latency stayed unmeasured. On 2026-12-26 the owner asked to
continue advancing the DR-0060 gate measurements. The S3 cold-volume path is measurable on this
host with MinIO over loopback and the community edition's AWS plugin. This Change records that
probe and what it leaves unproved.

## What Changes

- Add `docs/decisions/dr-0081-dolphindb-s3-cold-volume-gate.md` with `decision_id: DR-0081`,
  `decision_status: accepted`, `date: 2026-12-26`, `relations.updates: DR-0060`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It records the AWS plugin install, the `s3Endpoint` HTTP boolean, the migration to
  MinIO, read-only and reads, latency over loopback, `dropPartition`, warm-back attempts and
  the automatic-check result, with the limits of the probe.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0081 under
  `relations.updated_by` and add a "(Added to by DR-0081.)" passage under Evidence and Revisit.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0081" and a
  new row records DR-0081 as Accepted on 2026-12-26.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a measurement and changes no requirement; it sets `skip_specs: true`.

## Impact

- `docs/decisions/dr-0081-dolphindb-s3-cold-volume-gate.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-s3-cold-volume-gate/` (proposal, design, tasks).
- No package, test or behaviour is changed. The probe and its results stay in the ignored local
  evidence directory `build/evidence/dolphindb-s3-cold-volume/`.
- Out of scope: Alibaba Cloud OSS as a cold volume; a real S3 bucket or wide-area network; the
  HA stream write rate; paid-licence billing; a DolphinDB server on a second host; a
  physical second host.
