# Tasks: Fix Hosted CI Bootstrap Path

---

## Status

- State: in_progress
- Progress: 13/13 completed
- Last Updated: 2026-05-12

---

## Change Preparation

- [x] 0.1 Classify the hosted failure as GitLab CI command bootstrap path drift.
- [x] 0.2 Route the behavior change to `proof-lane-execution`.
- [x] 0.3 Confirm the stable runtime root must be registered in artifact policy.

---

## Implementation

- [x] 1.1 Move hosted GitLab helper binaries and `di-effect` PATH bootstrap to `var/tools/ci/bin`.
- [x] 1.2 Move GitLab local emulator helper bootstrap to the same stable runtime root.
- [x] 1.3 Register `var/tools/ci` as a governed runtime subject.
- [x] 1.4 Add regression tests for GitLab CI bootstrap paths and artifact policy registration.
- [x] 1.5 Record the failure pattern in CI docs and the CI emulator drift skill reference.

---

## Validation

- [x] 2.1 Run OpenSpec change validation.
- [x] 2.2 Run targeted unit, formatting, template sync, and var layout checks.
- [x] 2.3 Run GitLab local `ci_fast`.
- [x] 2.4 Run GitHub `act` fast.
- [x] 2.5 Run closeout gates and archive the change through official OpenSpec semantics.
