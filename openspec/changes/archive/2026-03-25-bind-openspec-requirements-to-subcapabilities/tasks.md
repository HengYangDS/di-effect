# Tasks: Bind OpenSpec Requirements to Sub-capabilities

______________________________________________________________________

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-03-25

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions and why no parallel taxonomy registry is needed.

______________________________________________________________________

## Implementation

- [x] 1.1 Extend taxonomy parsing helpers and spec validation to parse `Sub-capability` requirement ownership metadata for live and delta specs.
- [x] 1.2 Update OpenSpec templates and guidance so future spec authoring includes requirement-level ownership by default.
- [x] 1.3 Backfill live capability specs with canonical `Sub-capability` ownership metadata.

______________________________________________________________________

## Validation

- [x] 2.1 Run focused OpenSpec and unit validation for taxonomy parsing and spec checks.
- [x] 2.2 Run `openspec validate --changes` and `python -m scripts.checks.check_openspec_change_completeness`.
- [x] 2.3 Run `openspec validate --specs` and `python -m scripts.checks.check_spec_deltas` after the live-spec backfill.
- [x] 2.4 Update task state and evidence after verification.
