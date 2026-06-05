# Tasks: Python 3.14 Docstring Parser Compatibility

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-06-05

---

## Change Preparation

- [x] 0.1 Confirm hosted Python 3.14 failure mode and command-plane help import boundary.
- [x] 0.2 Confirm runtime-readiness capability coverage for shared docstring-parser compatibility.

---

## Implementation

- [x] 1.1 Extract the docstring-parser compatibility adapter from the pydoclint runner into a shared
  package-owned module.
- [x] 1.2 Install the shared adapter before Cyclopts delegated app invocation.
- [x] 1.3 Rebind pydoclint wrapper and dev-toolchain readiness checks to the shared adapter.

---

## Validation

- [x] 2.1 Run focused pydoclint compatibility tests.
- [x] 2.2 Run focused Cyclopts runtime tests.
- [x] 2.3 Run the command-plane help contract or focused command help regression.
