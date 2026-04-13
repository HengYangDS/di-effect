# Tasks: govern-compat-import-authority-derivation

______________________________________________________________________

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

- Retired the duplicate `compat_imports` policy surface and moved typing-backport governance into
  `py36_compat`.
- Rebased `check_compat_imports` on canonical authority derivation and refreshed governance docs /
  spec deltas.
- Validation ran successfully for targeted pytest, compat import proof, ruff, governance mapping
  generation, OpenSpec validation, and `git diff --check`.
- Direct `check_py36_compat` still reports four pre-existing repository failures outside this
  change's touched files.

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm this change should replace duplicate policy authority instead of adding more drift checks.
- [x] 0.2 Route the change to `proof-baseline`.

______________________________________________________________________

## Implementation

- [x] 1.1 Move typing-backport governance into `py36_compat` and extend its loader/tests.
- [x] 1.2 Retire `compat_imports` policy files, loader/tests, and config registrations.
- [x] 1.3 Refactor `check_compat_imports` to derive from `compat_capability_authority` and `py36_compat`.
- [x] 1.4 Update proof-baseline and governance docs to describe authority derivation instead of policy convergence.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted pytest plus direct compat import / py36 proof checks.
- [x] 2.2 Run repo formatting/lint/spec validation and generated-governance refresh, then confirm `git diff --check`.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the active change after `integration/dev -> dev` closure is complete.
