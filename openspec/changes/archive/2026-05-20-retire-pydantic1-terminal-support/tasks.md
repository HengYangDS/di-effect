# Tasks: Retire Pydantic 1 Terminal Support

---

## Change Preparation

- [x] 0.1 Create active OpenSpec change.
- [x] 0.2 Identify live Pydantic 1 code, proof, requirement, and design-prep surfaces.

## Status

- State: archived
- Progress: 12/12 completed
- Last Updated: 2026-05-20

## Implementation

- [x] 1.1 Remove Pydantic 1 optional requirement config, lock generation, install routing, and CI
  proof lanes.
- [x] 1.2 Retire stdlib Pydantic 1 loader/validation helpers without forwarding aliases.
- [x] 1.3 Make core Pydantic model resolution require `model_validate`.
- [x] 1.4 Regenerate optional requirements, lockfiles, CI projections, runbooks, catalogs, and
  quality inventories.
- [x] 1.5 Record design-prep Pydantic 1/Python 3.6 fact resolution in the live ledger.

## Validation

- [x] 2.1 Run focused runtime and tooling unit tests.
- [x] 2.2 Run optional requirement generator check.
- [x] 2.3 Run CI template projection check.
- [x] 2.4 Run OpenSpec validation.
- [x] 2.5 Run strict audits or the narrow strict-push preflight surfaces needed by closeout.

---

## Worktree

Archived from `task/post-lts-pydantic1-target-cleanup`.
