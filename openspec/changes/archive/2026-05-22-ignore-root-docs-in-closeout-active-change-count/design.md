# Design: Ignore Root Docs In Closeout Active Change Count

---

## Decision

Treat a branch-diff path as an active OpenSpec change only when it has a concrete file below an
active change directory: `openspec/changes/<slug>/<file>`.

This keeps root workflow docs and archive paths out of active-change review while preserving the
existing manual review behavior when a task branch changes more than one active change directory.

---

## Proof

- Unit coverage proves root workflow docs do not trigger `multiple_active_changes`.
- Existing multi-change unit coverage proves real active change directories still trigger review.
- OpenSpec validation proves the updated lifecycle contract.
