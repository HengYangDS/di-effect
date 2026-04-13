# Tasks: close-compat-authority-wrapper-chains

______________________________________________________________________

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the follow-up scope is limited to transitive wrapper-chain closure.
- [x] 0.2 Route the change to `layer-direction` and `proof-baseline`.

______________________________________________________________________

## Implementation

- [x] 1.1 Refine the compatibility-authority checker to resolve same-module passthrough chains.
- [x] 1.2 Record the retained `pmap` / `to_pmap` aliases as explicit policy exceptions with
  renewal metadata and prefer `pmap` in touched call sites and docs.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted pytest coverage for the checker refinement and policy-loader review-window
  behavior.
- [x] 2.2 Run `ruff check`, the direct compatibility-authority check, OpenSpec validation, and
  `git diff --check`.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the task branch lands in `dev`.
