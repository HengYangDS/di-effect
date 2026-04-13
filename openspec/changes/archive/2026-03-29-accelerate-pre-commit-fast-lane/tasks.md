# Tasks: Accelerate Pre-Commit Fast Lane

______________________________________________________________________

## Status

- State: archived
- Progress: 12/12 completed
- Last Updated: 2026-03-29

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the pre-commit latency pattern from hook telemetry and representative
  repro runs.
- [x] 0.2 Route the behavior change to `proof-lane-execution`.
- [x] 0.3 Record the fast-lane and autofix-retry design decisions.

______________________________________________________________________

## Implementation

- [x] 1.1 Narrow `.githooks/pre-commit` autofix-only retries to the auto-fixed file set.
- [x] 1.2 Add a tracked fast-lane pre-commit config and prefer it for ordinary local
  commits.
- [x] 1.3 Prefer the host toolchain for the default fast lane while preserving Docker as an
  explicit fallback.
- [x] 1.4 Remove unnecessary always-run execution-boundary dispatch from the default commit
  path.
- [x] 1.5 Route `.pre-commit-fast.yaml` through a scoped runner that reuses `pre-commit`
  hook environments while avoiding repository-wide diff probes.
- [x] 1.6 Make the Docker fallback honor the resolved fast config and scoped runner path.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted hook unit tests plus quality-inventory sync checks for the new
  runtime surface.
- [x] 2.2 Reproduce host-vs-Docker fast-lane timing on a representative local batch,
  including the scoped-runner comparison.
- [x] 2.3 Push the fast-lane update to `origin/dev` and record the resulting ref and
  remaining timing trade-offs.
