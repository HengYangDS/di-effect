# Proposal: Measure the DolphinDB Cold Volume (Tiered Storage) Gate

## Why

DR-0078 adopted tiered storage for the DolphinDB windows: `setRetentionPolicy` with
`hoursToColdVolume` moves older partitions to cold volumes in DolphinDB's own format, read-only
after migration, and the record listed the cold-volume read latency and the OSS cold volume as
not measured. On 2026-12-26 the owner asked to continue advancing the DR-0060 gate
measurements. The cold-volume mechanism is the remaining gate item measurable on this host
without a vendor licence, a second host or an object-storage account. This Change records a
loopback probe of the mechanism on DolphinDB 3.00.6 community edition and what it leaves
unproved.

## What Changes

- Add `docs/decisions/dr-0079-dolphindb-cold-volume-gate.md` with `decision_id: DR-0079`,
  `decision_status: accepted`, `date: 2026-12-26`, `relations.updates: DR-0060`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It records the measured migration, deletion, read-only and latency results, and the
  limits of the probe.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0079 under
  `relations.updated_by` and add a "(Added to by DR-0079.)" passage under Evidence and Revisit.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0079" and a
  new row records DR-0079 as Accepted on 2026-12-26.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a measurement and changes no requirement; it sets `skip_specs: true`.

## Impact

- `docs/decisions/dr-0079-dolphindb-cold-volume-gate.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-cold-volume-gate/` (proposal, design, tasks).
- No package, test or behaviour is changed. The probe and its results stay in the ignored local
  evidence directory `build/evidence/dolphindb-cold-volume/`.
- Out of scope: HA stream write rate; paid-licence billing; a DolphinDB server on a second
  host; a physical second host or wide-area network; the OSS cold volume; cold-volume read
  latency on an HDD or S3.
