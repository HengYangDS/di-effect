# Proposal: Measure the DolphinDB-Side Gates on Loopback

## Why

DR-0060 accepted DolphinDB as the primary warehouse and compute hub with its gates unmeasured;
the revision Change `dolphindb-lake-fusion-revision` names the DolphinDB-side gate Change as step
3 of its Change sequence: Orca throughput,
checkpoint recovery time, exactly-once conditions, licence billing, OIDC and HA stream write
rate. On 2026-12-21 the owner asked to continue with the next implementation Change. This
Change runs the gates that fit one loopback host and the free trial licence and records their
results in a decision record; the gates that need another node or a vendor quote stay open.

## What Changes

- Add `docs/decisions/dr-0065-dolphindb-gate-measurement.md` with `decision_id: DR-0065`,
  `decision_status: accepted`, `date: 2026-12-21`, `relations.updates: DR-0060`, and the five
  sections Context; Decision; Alternatives Rejected; Consequences and Boundary; Evidence and
  Revisit. It records the Orca throughput figure, the checkpoint recovery and exactly-once
  results, the licence fields and node cap, the OAuth-not-OIDC finding and the gates that stay
  open.
- Update `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`: add DR-0065 under
  `relations.updated_by` and an "(Added to by DR-0065.)" mark with its link on the gate sentence
  and on the not-yet-measured sentence it adds to.
- Update `docs/decisions/README.md`: the DR-0060 row reads "Accepted, updated by DR-0065" and a
  new row records DR-0065 as Accepted on 2026-12-21.
- Write the Change's `proposal.md`, `design.md` and `tasks.md`, with `skip_specs: true` in
  `.openspec.yaml`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This Change records gate measurements and changes no requirement; it sets
`skip_specs: true`.

## Impact

- `docs/decisions/dr-0065-dolphindb-gate-measurement.md`,
  `docs/decisions/dr-0060-dolphindb-primary-lakehouse.md`, `docs/decisions/README.md`.
- `openspec/changes/dolphindb-gate-measurement/` (proposal, design, tasks).
- No package, test or behaviour is changed by this Change. The measurement scripts and raw
  results stay in the ignored local evidence directory `build/evidence/dolphindb-gate-measurement/`.
- Out of scope: cross-host object-storage latency, Arrow pull speed and type fidelity beyond
  DR-0060's loopback figure, the catalog authorization boundary, paid-edition licence billing,
  and choosing an identity route.
