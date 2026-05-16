# Design: enforce-archived-task-state

---

## Decision

Use the existing `archive-layout` command as the repo-local archive closeout guard for both path
shape and archived task state. The command already runs after OpenSpec archive workflows, and the
live `change-lifecycle` spec already requires archived `tasks.md` files to declare archived state
and complete progress.

---

## Rules

- Archived `tasks.md` must contain a `## Status` section.
- Archived `tasks.md` must declare `State: archived`.
- Archived `tasks.md` must include at least one checklist item.
- `Progress` must match checked and total checklist counts.
- All archived checklist items must be complete.
- Deferred downstream work must be documented as plain follow-up ledger text, not unchecked
  archive tasks.

---

## Reasoning

Archived changes are evidence, not active planning queues. Keeping incomplete checklist items inside
archive files forces agents to treat history as active work, inflates coordination context, and
obscures the real current backlog. A strict archive check prevents this from recurring while keeping
future work visible as non-checklist notes.
