# Tasks: Stabilize SSOT metadata checks

______________________________________________________________________

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-03-31

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the metadata contract stays scoped to governed SSOT docs rather than all markdown
  in the repository.
- [x] 0.2 Route the behavior through existing `document-lifecycle` and `proof-lane-execution`
  capabilities instead of creating a new docs-governance capability.

______________________________________________________________________

## Implementation

- [x] 1.1 Update `check_ssot_metadata` to support changed-scope defaults, explicit `--all`,
  advisory `--warn-only`, and current ADR metadata aliases.
- [x] 1.2 Update doc-check planning and docs policy catalog helpers to pass explicit markdown
  targets when known and `--all --warn-only` for broad SSOT-root fallback.
- [x] 1.3 Refresh governed docs and generated output surfaces so the tracked metadata matches the
  enforced contract.
- [x] 1.4 Codify the parser-stable metadata block contract in repository rules, contributor
  guidance, and OpenSpec requirement text.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted SSOT metadata and doc-check regression tests for the changed script surfaces.
- [x] 2.2 Run `check_ssot_metadata --all`, `check_module_layout --changed-only --no-cache`, and
  `check_spec_deltas` after the OpenSpec delta is in place.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after merge and synchronize any promoted live specs.
