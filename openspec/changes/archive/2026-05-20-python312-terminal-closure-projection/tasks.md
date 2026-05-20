# Tasks: Python 3.12 Terminal Closure Projection

---

## Change Preparation

- [x] 0.1 Create active OpenSpec change.
- [x] 0.2 Inspect current capsule, epoch readiness, design-prep slice projection, and tests.

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-05-20

## Implementation

- [x] 1.1 Add explicit current-LTS terminal closure projection for empty retained design-prep
  queues.
- [x] 1.2 Make execution capsule select `switch-python312-epoch` when no current-LTS or deferred
  design-prep entries remain.
- [x] 1.3 Make Python 3.12 readiness report deferred evidence as `cleared` when deferred counts are
  zero.

## Validation

- [x] 2.1 Run focused design-prep slice tests.
- [x] 2.2 Run focused Python 3.12 epoch readiness tests.
- [x] 2.3 Run focused execution capsule tests.
- [x] 2.4 Run OpenSpec validation and archive-layout checks.

---

## Worktree

Archived from `task/python312-terminal-closure-projection`.
