# Tasks: CI Hook Runtime Contract Convergence

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-07-14

---

## Change Preparation

- [x] 0.1 Reproduce the policy failures and confirm the Homebrew Python 3.14 `attrs` import gap.
- [x] 0.2 Route the runtime behavior to the existing `proof-lane-execution` capability.
- [x] 0.3 Record the bounded dependency, JSON boundary, and hook-admission design.

---

## Implementation

- [x] 1.1 Add failing hook resolver regressions for default host-env preference, bounded external
  override admission, and import-ready candidate probing.
- [x] 1.2 Declare the CI pipeline's canonical pre-commit dependency and replace the direct test JSON
  parse with the repository test loader.
- [x] 1.3 Implement the smallest hook resolver change that satisfies the new admission contract.

---

## Validation

- [x] 2.1 Run focused CI/runtime-policy/hook tests and the affected policy gates.
- [x] 2.2 Rebuild and check DocOS artifacts; validate the OpenSpec change and live-spec diff.
- [x] 2.3 Run the explicit Python 3.12/3.13/3.14 matrix and record closeout evidence.
