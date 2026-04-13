# Tasks: Harden compat capability authority

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

- Confirmed the live drift is a compatibility-authority governance gap, not an isolated helper
  naming issue.
- Added a tracked `compat_capability_authority` policy and sidecar metadata.
- Added repo-local policy helpers and the `check_compat_capability_authority` proof gate.
- Wired the gate into `run_policy` and config-layout regression coverage.
- Removed the redundant `_to_thread(...)` passthrough from `async_resolver` and pointed the call
  site at the canonical local shim.
- Extended the checker to resolve same-module wrapper chains and kept `to_pmap` as one explicit
  bounded legacy allowlist entry while moving touched governed consumers to `pmap`.
- Updated ADR-008, ADR-032, and repo appendix references so the single-authority rule is explicit.
- Refreshed the generated governance mapping, quality tooling inventory, DocOS catalog, and design
  doc count surfaces touched by the new policy and proof step.
- Verified that the only remaining `run_policy --mode fast --changed-only` failure is the unrelated
  `check_script_private_access` baseline debt already reproducible on clean `dev`.

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the active WIP is a canonical-compat-authority hardening change rather than a
  broad compatibility API redesign.
- [x] 0.2 Route the change to `layer-direction` and `proof-baseline`.

______________________________________________________________________

## Implementation

- [x] 1.1 Add the tracked compatibility-authority policy and policy-loader support.
- [x] 1.2 Add and wire the repo-local authority checker plus run-policy/config-layout coverage.
- [x] 1.3 Remove the touched redundant wrapper and update the related docs/ADR surfaces.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted pytest coverage for the new policy, checker, policy-step/config-layout
  wiring, and the touched `pmap` consumers.
- [x] 2.2 Run the checker directly, run `openspec validate --changes` / `openspec validate --specs`,
  and run `python -m scripts.run.run_policy --mode fast --changed-only`, isolating the remaining
  non-change failure to pre-existing repo baseline debt.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after local-first validation passes and the branch is integrated into
  `dev`.
