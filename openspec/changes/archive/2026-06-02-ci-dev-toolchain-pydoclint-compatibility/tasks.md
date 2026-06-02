# Tasks: CI Dev-Toolchain Pydoclint Compatibility

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-06-02

## 1. Implementation

- [x] 1.1 Extend the pydoclint compatibility adapter to load `docstring_parser.common` before
  package initialization completes when normal import fails.
- [x] 1.2 Reset failed `docstring_parser` import state while preserving the patched `common` module.
- [x] 1.3 Add focused tests for the hosted mixed-package bootstrap failure.

## 2. Specification

- [x] 2.1 Update the runtime-readiness spec delta for package-init bootstrap compatibility.
- [x] 2.2 Validate the OpenSpec change and spec deltas before archive.

## 3. Verification

- [x] 3.1 Run focused pydoclint runner and dev-toolchain tests.
- [x] 3.2 Run `di-effect repo check runtime dev-toolchain`.
- [x] 3.3 Run changed tests, layout, OpenSpec, docs, skill, and fast policy gates.
