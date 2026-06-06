# Proposal: tox-command-plane-projection

## Summary

Route autonomy rollout tox-matrix projection through the registered command-plane surface instead of
preserving a bare `tox` command row.

## Problem

The repository keeps `tox.ini` as a matrix projection, but the canonical executable surface for the
Docker-backed Python matrix is `di-effect test tox-matrix`. The full autonomy rollout projection
still built a direct bare tox command, which preserved a second executable path for the same matrix
lane.

## Scope

- Update autonomy full-rollout command construction to use `test.tox-matrix` from the command-plane
  registry.
- Add focused regression coverage for the generated command vector.
- Extend `proof-lane-execution` so rollout automation cannot reintroduce bare tox as a second matrix
  entrypoint.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=tox-matrix-command-plane-projection; reuse=extend; change=rollout
  runtime tox matrix rows use `di-effect test tox-matrix` rather than bare `tox`.

## Non-Goals

- Removing `tox.ini`.
- Changing tox envlist semantics.
- Changing hosted CI Python matrix behavior.
