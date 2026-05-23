# Tasks

- State: archived
- Progress: 12/12 completed

## Change Preparation

- [x] Create OpenSpec change artifacts for removing the foundation package.
- [x] Identify runtime primitives that must move instead of being deleted.

## Implementation

- [x] Move map backend, dynamic typing, and SDK boundary helpers to `di-effect-core`.
- [x] Replace foundation wrapper imports with stdlib, `attrs`, or core imports.
- [x] Delete `packages/di-effect-foundation` and wrapper-specific tests.
- [x] Update package dependencies and generated requirements.
- [x] Rewrite portability governance as retired-namespace enforcement.
- [x] Update active docs, ADRs, and generated summaries.
- [x] Harden tooling-list synchronization so retired package directories cannot enter mypy targets
  through filesystem globbing.

## Validation

- [x] Compile changed package sources.
- [x] Run focused changed-scope tests and policy checks.
- [x] Run closeout, promote to integration branches, and push without CI skip.

## Status

Implementation, focused validation, closeout, promotion, push, and hosted CI validation are
complete.
