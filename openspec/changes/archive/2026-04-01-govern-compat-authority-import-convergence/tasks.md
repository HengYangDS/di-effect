# Tasks: govern-compat-authority-import-convergence

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the scope is compatibility authority/import policy convergence, not general import-scan redesign.
- [x] 0.2 Route the change to `proof-baseline`.

______________________________________________________________________

## Implementation

- [x] 1.1 Extend the compat capability authority catalog and loader with structured import-governance metadata.
- [x] 1.2 Fill compat-import policy coverage gaps for the currently governed authorities.
- [x] 1.3 Make `check_compat_imports` fail authority/import policy drift.
- [x] 1.4 Add targeted loader and checker tests for convergence and newly banned raw imports.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted pytest for compat authority policy, compat imports policy, and compat import checks.
- [x] 2.2 Run `ruff check`, the direct `check_compat_imports` gate, targeted OpenSpec change validation, and `git diff --check`.
