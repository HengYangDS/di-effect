# Tasks: Refactor Repo Ontology and Control Plane

______________________________________________________________________

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-03-26

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions and migration posture.

______________________________________________________________________

## Implementation

- [x] 1.1 Introduce the repo-wide OpenSpec change, capability routing, and delta specs for ontology, modeling, layer semantics, package isolation, document control, and proof surfaces.
- [x] 1.2 Publish ADR-038, bp-022, and the initial `.config/tooling/repo/meta/` skeleton.
- [x] 1.3 Update global context, indexes, stable paths, and registry entries so the new ontology surfaces are discoverable.
- [x] 1.4 Add RepoOS readers, validators, and generated views under `di-effect-tooling` while preserving current entrypoints.
- [x] 1.5 Rewrite package-tier and layer policy files into asset-kind and surface-role contracts.

______________________________________________________________________

## Validation

- [x] 2.1 Run official OpenSpec validation and inspect the new change status.
- [x] 2.2 Run targeted docs and machine-doc governance checks for ADR-038, bp-022, and `.config/tooling/repo/meta/`.
