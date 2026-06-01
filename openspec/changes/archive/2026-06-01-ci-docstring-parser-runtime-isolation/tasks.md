# Tasks: CI Docstring Parser Runtime Isolation

---

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-06-01

---

## Change Preparation

- [x] 0.1 Capture the hosted GitLab 3.12 failure and classify it as runtime dependency/import drift.
- [x] 0.2 Add OpenSpec runtime-readiness delta for command-plane import readiness.

## Implementation

- [x] 1.1 Extend the pydoclint compatibility runner to provide the missing docstring-parser symbols.
- [x] 1.2 Add focused tests proving pydoclint import readiness under official docstring-parser.
- [x] 1.3 Add or tighten command-plane help proof so root help catches this conflict before remote
  CI.

## Validation

- [x] 2.1 Run focused pydoclint, root help, and runtime import tests/checks.
- [x] 2.2 Run OpenSpec, docs, skill, layout, module dependency, runtime-readiness, and fast-cached
  policy validation.
