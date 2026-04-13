# Tasks: Restore config-layout artifact literal coverage

______________________________________________________________________

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-03-30

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the live `proof-baseline` spec already owns OpenSpec and collaboration artifact-literal governance.
- [x] 0.2 Keep the recovery limited to proof-surface residue that never landed from the global stash.
- [x] 0.3 Record the change as a lightweight design instead of changing checker ownership or runtime semantics.

______________________________________________________________________

## Implementation

- [x] 1.1 Restore the missing artifact-literal regression cases in a dedicated config-layout test module.
- [x] 1.2 Preserve current checker behavior and repository no-shim boundaries.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted pytest for `tests/unit/scripts/test_check_config_layout.py` and `tests/unit/scripts/test_check_config_layout_artifact_literals.py`.
- [x] 2.2 Run `openspec validate restore-config-layout-artifact-literal-coverage`.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after the proof recovery lands on the primary branch and the replaced stash entry is dropped.
