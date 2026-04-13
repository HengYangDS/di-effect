# Tasks: Harden task closeout review guards

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-04-01

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the bad signal is misclassified closeout readiness, not a git transport failure.
- [x] 0.2 Keep the scope under `control-plane-coordination`.

---

## Implementation

- [x] 1.1 Add review-guard heuristics for oversized or stale unlanded task branches.
- [x] 1.2 Make `closeout_task_branch` fail closed when the audit classification requires manual
  review.
- [x] 1.3 Add unit coverage for multi-change and high-divergence review classification.

---

## Validation

- [x] 2.1 Run targeted unit coverage for `task_closeout` and the audit script wrapper.
- [x] 2.2 Run `openspec validate --changes`, `git diff --check`, and re-run the local audit against
  the real backlog.

---

## Closeout

- [x] 3.1 Integrate the guard into local `dev` and archive the change.
