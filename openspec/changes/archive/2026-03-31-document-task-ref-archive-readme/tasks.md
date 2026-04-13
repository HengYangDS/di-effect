# Tasks: Document task-ref archive helper inventory

______________________________________________________________________

## Status

- State: archived
- Progress: 7/7 completed
- Last Updated: 2026-03-31

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm `scripts/README.md` is the remaining canonical helper-inventory gap after the
  runbook/onboarding updates.
- [x] 0.2 Route the discoverability behavior through `document-lifecycle` and add a matching delta
  spec.
- [x] 0.3 Keep the scope limited to helper-inventory sync rather than widening into a broader
  scripts index rewrite.

______________________________________________________________________

## Implementation

- [x] 1.1 Add `archive_task_branch_refs` to the Git helper inventory in [`scripts/README.md`](../../../../scripts/README.md).

______________________________________________________________________

## Validation

- [x] 2.1 Run scoped documentation link and diff validation for the changed helper inventory docs.
- [x] 2.2 Run `openspec validate --changes` and keep the task status synchronized with the actual
  implementation state.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after merge.
