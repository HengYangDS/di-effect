# Tasks: close-compat-authority-wrapper-chains

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-04-01

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the follow-up scope is limited to transitive wrapper-chain closure.
- [x] 0.2 Route the change to `layer-direction` and `proof-baseline`.

---

## Implementation

- [x] 1.1 Refine the compatibility-authority checker to resolve same-module passthrough chains.
- [x] 1.2 Record the retained `pmap` / `to_pmap` aliases as explicit policy exceptions with renewal
  metadata and prefer `pmap` in touched call sites and docs.

---

## Validation

- [x] 2.1 Run targeted pytest coverage for the checker refinement and policy-loader review-window
  behavior.
- [x] 2.2 Run `ruff check`, the direct compatibility-authority check, OpenSpec validation, and
  `git diff --check`.

---

## Closeout

- [x] 3.1 Archive the change after the task branch lands in `dev`.
