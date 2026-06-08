# Proposal: Proof Delivery Pilot Contract Pack

---

## Why

The changed-scope proof graph pilot already compares an advisory backend closure with the repo-local
baseline, but the evidence packet stops at proof selection. The terminal architecture also names
Pants and Dagger as target-design role membranes. Agents need a compact proof-delivery contract pack
that joins those two membranes without implying current runtime activation.

This change keeps Pants and Dagger as advisory provider membranes. It adds a repo-owned contract
pack that states the transition plan, proof graph comparison, Dagger delivery parity posture,
negative promotion gates, rollback path, and agent inspection order.

---

## What Changes

In scope:

- Add a proof-delivery pilot contract pack builder on the changed-scope proof graph surface.
- Add validation that the pack keeps runtime activation forbidden and includes Pants/Dagger
  membranes.
- Add negative promotion gates for proof graph false negatives and missing delivery evidence parity.
- Add focused tests for advisory-only success and both blocking cases.

Out of scope:

- No Pants runtime activation.
- No Dagger runtime activation.
- No CI pipeline replacement.
- No new source of proof-selection truth outside repo-owned changed-scope artifacts.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-lane-execution`: subject=proof-delivery-pilot-contract-pack; reuse=extend; change=extend
  changed-scope proof graph pilot packets with an advisory proof-delivery contract pack that joins
  Pants proof selection and Dagger delivery membranes while keeping runtime activation forbidden;
  facet:lifecycle=authoring,validation; facet:surface=schema; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/changed_scope/proof_graph/packet.py
    tests/unit/di_effect_tooling/repo/runtime/changed_scope/proof_graph/test_packet.py
    ```

- Interfaces, migrations, or operational risks:

  - The new pack is a library-level contract projection only.
  - Existing proof graph packet shape remains intact.
  - A passing advisory pack does not allow runtime activation; it only clears the contract pack's
    negative promotion blockers.
