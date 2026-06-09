# Python 3.12 Terminal Dependency Cleanup

## Summary

Move the active Python epoch from a transitional `3.12-3.13` posture to a terminal `3.12-3.14`
support window, raise stale low dependency floors that kept pre-epoch assumptions alive, and make
readiness report package upper-bound drift as a blocker.

## Why

The Python 3.12 epoch switch is landed, but active metadata still carries a partial support window
and old floor values such as `typing-extensions>=4.0`, `pytest>=6.0`, and `click>=8.0`. That makes
strict push repeat work: proof gates see the epoch as ready while package metadata and matrix
defaults still encode an older transition target.

## What Changes

- Extend canonical package metadata, dev markers, tox matrix defaults, and user-facing support text
  from Python `3.12-3.13` to `3.12-3.14`.
- Raise direct runtime/dev dependency floors to the locked versions proven by this change.
- Extend Python epoch readiness so package upper bounds that exclude the active max version become
  machine-readable blockers.
- Preserve post-LTS extraction corpus facts as deferred evidence; this change does not delete the retained
  archived extraction worktree or claim target-backend execution.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runtime-readiness`: subject=python-epoch; reuse=extend; change=Python 3.12 epoch readiness must
  report the terminal Python 3.12-3.14 support window and block package upper-bound drift
- `proof-baseline`: subject=dependency-proof; reuse=extend; change=dependency proof must reject
  stale direct dependency floors after lock evidence moves forward
- `package-isolation`: subject=package-metadata; reuse=extend; change=active package metadata must
  declare the terminal Python 3.12-3.14 support window rather than the retired runtime-floor compatibility
  range
