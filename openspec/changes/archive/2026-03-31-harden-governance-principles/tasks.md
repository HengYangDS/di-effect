# Tasks: Harden governance principles and backend coverage reporting

______________________________________________________________________

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-03-31

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm principle and vocabulary truth belongs in repo-meta rather than in generated
  reports or docs-domain control planes.
- [x] 0.2 Route the work to existing capabilities instead of introducing a new governance
  capability.

______________________________________________________________________

## Implementation

- [x] 1.1 Add tracked principle and vocabulary registries plus kernel-registry/schema support for
  principle-aware governance planning.
- [x] 1.2 Publish principle registry and coverage proof sets through the kernel registry snapshot and policy
  inventory surfaces.
- [x] 1.3 Extend quality inventory, scorecard, and universal-gate reporting with principle backend
  coverage and central-exception semantics.
- [x] 1.4 Retire the temporary module-layout baseline by splitting governance-kernel and quality
  inventory helpers into package-owned support modules while preserving the stable wrappers.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted governance kernel, principle, quality inventory, and universal-gate checks
  and unit suites for the changed surfaces.
- [x] 2.2 Re-run blocking pre-commit gates after the tracked OpenSpec delta and module-layout
  baseline updates are in place.

______________________________________________________________________

## Closeout

- [x] 3.1 Archive the change after merge and synchronize any promoted live specs.
