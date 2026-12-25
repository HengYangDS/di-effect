# Proposal: Measure the DolphinDB Arrow Upload Beyond Loopback

## Why

DR-0060 lists "Arrow pull speed and type fidelity" among the gates that bound the accepted
direction; DR-0065 measured the upload direction only on loopback: a pyarrow table upload was
refused, a pandas upload stopped at DECIMAL64 and refused timezone-aware columns, the
string-to-decimal128 cast and exchange-local naive timestamps passed, PKEY dedup and update
worked, and a stream-table append of 100,000 rows took about a millisecond. DR-0072 measured
the pull beyond loopback and recorded the upload direction beyond loopback as still unmeasured.
On 2026-12-25 the owner asked to continue the DR-0060 gate measurement. This Change measures
the upload direction with the client in a second host across the Parallels VM bridge, and
records the results in a decision record.

## What Changes

- Add `docs/decisions/dr-0073-dolphindb-arrow-upload-xhost-gate.md` with `decision_id: DR-0073`,
  `decision_status: accepted`, `date: 2026-12-25`, `relations.updates: DR-0060`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It records the upload refusals, the exact conversions and the upload times for the
  client on host loopback and in the Parallels macOS guest across the VM bridge.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0073 under
  `relations.updated_by` and a "(Added to by DR-0073.)" mark with its link on the passage it
  adds.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0073" and a
  new row records DR-0073 as Accepted on 2026-12-25.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records a gate measurement and changes no requirement; it sets
`skip_specs: true`.

## Impact

- `docs/decisions/dr-0073-dolphindb-arrow-upload-xhost-gate.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-arrow-upload-xhost-gate/` (proposal, design, tasks).
- No package, test or behaviour is changed by this Change. The measurement script and raw
  results stay in the ignored local evidence directory
  `build/evidence/dolphindb-arrow-upload-xhost/`.
- Out of scope: row, column and purpose grants (O3), HA stream write rate, paid-licence billing,
  a physical or wide-area second host, the server on a second host, concurrency and multiple
  writers.
