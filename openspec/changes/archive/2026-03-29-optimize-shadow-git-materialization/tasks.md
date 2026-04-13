# Tasks: Optimize shadow git materialization

______________________________________________________________________

## Status

- State: archived
- Progress: 13/13 completed
- Last Updated: 2026-03-29

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the dominant remaining shadow setup cost sits in `.git/objects` transfer
  rather than in hook planning or the already-collapsed git probes.
- [x] 0.2 Route the behavior change to `proof-lane-execution` and retain a no-regression
  fallback contract.

______________________________________________________________________

## Implementation

- [x] 1.1 Split shadow git materialization into copied control metadata and reusable object
  store access.
- [x] 1.2 Resolve the source git object directory for both local-container and host-driven
  docker execution paths.
- [x] 1.3 Skip `.git/objects/**` during snapshot transfer when alternates can be written
  safely, and preserve full-copy fallback otherwise.
- [x] 1.4 Extract one shared shadow lifecycle helper used by both pre-commit and pre-push.
- [x] 1.5 Reuse one prepared explicit shadow root across the eligible pre-commit semantic
  batch.
- [x] 1.6 Rematerialize the explicit shadow root before autofix reruns that follow host-side
  staging.

______________________________________________________________________

## Validation

- [x] 2.1 Add regression coverage for object-skip snapshot behavior, alternates-file
  generation, and fallback semantics.
- [x] 2.2 Run targeted `pytest --no-cov` for the updated shadow and hook execution tests.
- [x] 2.3 Run targeted `ruff check` for the touched runtime and test files.
- [x] 2.4 Add regression coverage for same-invocation shared-shadow reuse and refresh-after-
  mutation behavior in pre-commit and pre-push helpers.

______________________________________________________________________

## Closeout

- [x] 3.1 Validate the active OpenSpec change and push the change to `origin/dev`.
