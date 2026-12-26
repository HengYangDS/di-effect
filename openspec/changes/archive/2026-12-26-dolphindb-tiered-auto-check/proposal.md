# Proposal: Record the DolphinDB Tiered-Storage Automatic Check Gate

## Why

DR-0079 measured the DolphinDB cold volume with the manual `moveHotDataToColdVolume` function
and left the scheduled hourly check unwaited; DR-0080 listed it unmeasured; DR-0081 measured
the S3 cold volume on MinIO over loopback and did not observe the automatic hourly check across
a 48-minute poll. On 2026-12-26 the owner asked to continue advancing the DR-0060 gate
measurements. The automatic check is measurable on this host on a local cold volume, and an
80-minute observation that crosses an hour boundary closes the open question either way.

## What Changes

- Add `docs/decisions/dr-0083-dolphindb-tiered-auto-check.md` with `decision_id: DR-0083`,
  `decision_status: accepted`, `date: 2026-12-26`, a `relations` block that updates DR-0060,
  and the five sections Context; Decision; Alternatives Rejected; Consequences and Boundary;
  Evidence and Revisit. It records that the background tiered-storage check was not observed
  to migrate or delete in 80 minutes on a single-node 3.00.6 server with a local cold volume.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0083 under
  `relations.updated_by` and add an "(Added to by DR-0083.)" passage under Evidence and
  Revisit.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0083" and
  a new DR-0083 row follows DR-0082.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a measurement and changes no requirement; it sets `skip_specs: true`.

## Impact

- `docs/decisions/dr-0083-dolphindb-tiered-auto-check.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-tiered-auto-check/` (proposal, design, tasks).
- No package, test or behaviour changes. The probe and its results stay in the ignored local
  evidence directory `build/evidence/dolphindb-cold-volume/`.
- Out of scope: whether the check runs in cluster mode or after a longer interval; HA stream
  write rate; paid-licence billing; the OSS cold volume; a DolphinDB server on a second host;
  a physical second host or wide-area network.
