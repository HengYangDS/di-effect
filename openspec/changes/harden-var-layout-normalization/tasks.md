# Tasks

- State: active
- Progress: 4/5 completed
- Last Updated: 2026-05-22

## Change Preparation

- [x] Create OpenSpec change artifacts for var-layout normalization parity.

## Implementation

- [x] Extend `layout-state-var` normalization across registered artifact roots.
- [x] Add focused regression tests for reports, artifacts, evidence, tools, and canonical-name
  files.

## Validation

- [x] Run focused unit, lint, type, docstring, and module-layout checks.
- [ ] Run policy fast, closeout, and push without CI skip.

## Status

Implementation is in progress. The normalizer now covers the residue classes reported by the
var-layout policy gate; final policy and push validation remain.
