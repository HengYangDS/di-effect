# Tasks: Harden task branch archive root uniqueness

---

## Status

- State: archived
- Progress: 5/5 completed
- Last Updated: 2026-04-01

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the archive root collision can happen through the shared task-branch archive path,
  not only via one wrapper script.

---

## Implementation

- [x] 1.1 Make the default task-branch archive root allocator choose a unique sibling path when the
  same timestamped root already exists.
- [x] 1.2 Add focused unit coverage for repeated archive runs within the same second.

---

## Validation

- [x] 2.1 Run targeted unit coverage plus `openspec validate --changes`, `git diff --check`, and
  module-layout checks.

---

## Closeout

- [x] 3.1 Integrate the hardening into local `dev`.
