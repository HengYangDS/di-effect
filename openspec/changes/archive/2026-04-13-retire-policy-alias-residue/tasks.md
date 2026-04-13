# Tasks: Retire Policy Alias Residue

______________________________________________________________________

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-04-13

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the alias residue belongs to `kernel` residue erasure.
- [x] 0.2 Confirm canonical action-profile and import-boundary surfaces already exist.
- [x] 0.3 Record deletion and migration posture.

______________________________________________________________________

## Implementation

- [x] 1.1 Remove `layered_defaults_policy.py`.
- [x] 1.2 Remove `internal_imports_policy.py`.
- [x] 1.3 Remove the alias `check_layered_defaults.py` entrypoint.
- [x] 1.4 Remove alias-only tests and stale baseline rows.
- [x] 1.5 Update the unreleased changelog for the residue cleanup.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted kernel-policy tests for canonical policy modules.
- [x] 2.2 Validate active OpenSpec change completeness and artifact paths.
- [x] 2.3 Archive the change after closeout and live-spec synchronization.
