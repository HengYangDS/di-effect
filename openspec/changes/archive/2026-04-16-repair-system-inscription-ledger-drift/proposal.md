# Proposal: Repair System Inscription Ledger Drift

## Why

`system/inscription_ledger.toml` has drifted away from the current governance-kernel design.
The ledger currently points `proof_reference` at a deleted task branch and no longer carries the
canonical truth anchor consumed by governance reflection flows. The present bootstrap checks also
do not catch this class of drift.

---

## What Changes

- restore the `truth.canonical_source` anchor in `system/inscription_ledger.toml`
- replace the stale `proof_reference` with a stable archived proof path
- extend governance-kernel bootstrap validation to check inscription-ledger surface integrity
- add targeted tests that fail when the truth anchor is missing or a proof reference is broken

---

## Impact

- prevents silent drift in `system/` truth artifacts
- aligns ledger semantics with the current governance reflection design
- adds a local gate so broken inscription references are caught before integration
