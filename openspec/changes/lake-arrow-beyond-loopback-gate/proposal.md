# Proposal: Measure the DolphinDB Arrow Pull Beyond Loopback

## Why

DR-0060 lists Arrow pull speed and type fidelity among the gates that bound the accepted
direction and records its figure as a loopback measurement. DR-0065, DR-0069, DR-0070 and DR-0071
each left "Arrow pull speed and type fidelity beyond DR-0060's loopback figure" unmeasured. On
2026-12-25 the owner asked to continue the DR-0060 gate measurement. This Change runs that gate
with the DolphinDB server on the host and the Arrow client in the Parallels macOS guest across
the VM bridge, and records the results in a decision record.

## What Changes

- Add `docs/decisions/dr-0072-lake-arrow-beyond-loopback-gate.md` with `decision_id: DR-0072`,
  `decision_status: accepted`, `date: 2026-12-25`, `relations.updates: DR-0060`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It records the partition pull time over loopback and across the VM bridge for a
  DECIMAL table and a DOUBLE table, the connection time, the projection pull, the DECIMAL and
  timestamp values received at both positions, and what stays unmeasured.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0072 under
  `relations.updated_by` and a "(Added to by DR-0072.)" mark with its link on the passage it
  adds.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0072" and a
  new row records DR-0072 as Accepted on 2026-12-25.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a gate measurement and changes no requirement; it sets
`skip_specs: true`.

## Impact

- `docs/decisions/dr-0072-lake-arrow-beyond-loopback-gate.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/lake-arrow-beyond-loopback-gate/` (proposal, design, tasks).
- No package, test or behaviour is changed by this Change. The scripts and raw results stay in
  the ignored local evidence directory `build/evidence/lake-arrow-beyond-loopback/`.
- Out of scope: the DolphinDB server on a second host, a physical second host or wide-area
  network, the upload direction, HA stream write rate, paid-licence billing, row, column and
  purpose grants (O3).
