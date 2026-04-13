# Tasks: Cover Quality Inventory Run Surfaces

______________________________________________________________________

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-04-01

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm the scope boundary: cover only canonical CI templates and the runbook CLI
  inventory block, not arbitrary prose docs.
- [x] 0.2 Route the invariant to `proof-baseline` as a quality inventory coverage contract change.
- [x] 0.3 Record the design decision to reuse shared runbook parsing and existing CI policy paths.

______________________________________________________________________

## Implementation

- [x] 1.1 Extract a shared runbook CLI inventory loader under `di_effect_tooling.repo` and reuse it
  from the MCP runbook server.
- [x] 1.2 Extend quality inventory script coverage to treat tracked CI templates and runbook CLI
  inventory commands as direct coverage surfaces.
- [x] 1.3 Regenerate quality tooling inventory artifacts after the coverage-model change.

______________________________________________________________________

## Validation

- [x] 2.1 Add targeted regression tests for CI-template and runbook-inventory coverage.
- [x] 2.2 Run targeted pytest, quality inventory checks, and OpenSpec validation.

______________________________________________________________________

## Closeout

- [x] 3.1 Update change status and keep the branch local-first until the new task is explicitly
  integrated and archived.
