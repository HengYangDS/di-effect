# Tasks: Refactor OpenSpec Change Contract Helpers

______________________________________________________________________

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-03-27

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the staged helper/refactor scope and keep unrelated dirty-tree changes out
  of this change.
- [x] 0.2 Route validation semantics to `openspec-validation` and lifecycle semantics to
  `change-lifecycle`.
- [x] 0.3 Record why repo-local helpers remain additive wrappers over official OpenSpec
  surfaces.

______________________________________________________________________

## Implementation

- [x] 1.1 Extract shared proposal capability metadata and proposal contract helpers for
  routing and completeness consumers.
- [x] 1.2 Extract shared `tasks.md` status and archive outcome helpers for lifecycle-aware
  validation and archive closeout.
- [x] 1.3 Rewire completeness validation and archive closeout to use the shared helpers
  without widening scope beyond the staged OpenSpec tooling files.
- [x] 1.4 Add or update focused unit coverage for proposal contract parsing, tasks status,
  archive outcome handling, routing, completeness validation, and archive closeout.

______________________________________________________________________

## Validation

- [x] 2.1 Run `python -m scripts.checks.check_openspec_change_completeness`.
- [x] 2.2 Run `python -m scripts.run.run_policy --mode full`.
- [x] 2.3 Archive `refactor-openspec-change-contract-helpers` after live spec synchronization
  is intentionally finalized.
