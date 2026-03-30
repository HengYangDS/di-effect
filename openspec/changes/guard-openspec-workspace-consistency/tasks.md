# Tasks: Guard OpenSpec workspace consistency

---

## Status

- State: in-progress
- Progress: 2/8 completed
- Last Updated: 2026-03-30

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the current completeness check collapses duplicate lifecycle steady states and
  valid post-archive empty workspaces into weak diagnostics.

- [x] 0.2 Route the behavior to `openspec-validation` instead of redefining lifecycle authority.

---

## Implementation

- [ ] 1.1 Add one package-owned OpenSpec workspace consistency helper for active/archive slug
  overlap and pending lifecycle path diagnostics.

- [ ] 1.2 Extend `check_openspec_change_completeness` to fail duplicate active/archive slugs.
- [ ] 1.3 Extend `check_openspec_change_completeness` to explain valid post-archive empty
  workspaces without blocking canonical closeout commits.

---

## Validation

- [ ] 2.1 Add targeted unit coverage for the new helper and completeness-check reporting paths.
- [ ] 2.2 Run targeted OpenSpec and pytest validation for the changed validation surfaces.

---

## Closeout

- [ ] 3.1 Archive the change after validation passes and the workspace-consistency behavior is
  reflected in live specs.
