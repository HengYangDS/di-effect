# Design

## Decisions

1. Keep the command name `python312-readiness`. It remains the epoch floor identifier. The terminal
   support window is expressed inside the payload as `minimum_python=3.12`, `maximum_python=3.14`,
   and package upper-bound checks.
1. Use package metadata as the source of truth. Root `pyproject.toml`, package `requires-python`,
   tox defaults, and generated requirements move together. No separate compatibility policy is
   introduced.
1. Raise direct dependency floors only where current lock evidence already proves the version. This
   makes the change breaking but bounded: runtime packages stop advertising old dependency
   combinations that are no longer the active development shape.
1. Keep runtime backport removal out of this batch. `removed_runtime_namespace` still owns
   map-backend and helper modules. This batch removes stale version-window residue and adds a
   blocker for recurrence; broader physical package repartition remains a future, separately
   governed change.

## Evidence Strategy

- Focused unit tests for Python epoch readiness and matrix defaults.
- Dependency consistency/floor checks after generated requirements sync.
- Full policy run before archive and closeout.
