# Tasks: Defer CLI Framework Imports

______________________________________________________________________

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-04-13

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the leak belongs to `kernel` instead of a new capability.
- [x] 0.2 Confirm the public `cli.runtime` surface stays stable.
- [x] 0.3 Record the dependency-leak design and rollback posture.

______________________________________________________________________

## Implementation

- [x] 1.1 Make `di_effect_tooling.cli.runtime` defer `click` imports until CLI-only paths use them.
- [x] 1.2 Make `di_effect_tooling.cli.runtime` defer `typer` imports until CLI-only paths use them.
- [x] 1.3 Preserve click-exception normalization and existing runtime API shape.
- [x] 1.4 Add regression tests for lazy framework loading and non-CLI import safety.
- [x] 1.5 Update the unreleased changelog for the runtime decoupling.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted runtime tests with CLI frameworks present.
- [x] 2.2 Run the affected non-CLI check tests in a minimal environment without `click` or `typer`.
- [x] 2.3 Archive the change after closeout and live-spec synchronization.
