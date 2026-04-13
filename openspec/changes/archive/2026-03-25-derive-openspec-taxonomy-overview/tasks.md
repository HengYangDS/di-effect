# Tasks: Derive OpenSpec Taxonomy Overview

______________________________________________________________________

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-03-25

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions and the official-vs-local boundary.

______________________________________________________________________

## Implementation

- [x] 1.1 Extend the shared OpenSpec taxonomy helper to expose live overview metadata from capability boundary docs.
- [x] 1.2 Add a maintenance command that rewrites only the generated taxonomy overview block in `openspec/specs/README.md`.
- [x] 1.3 Add a validation command that fails when the published overview block drifts from live boundary docs.
- [x] 1.4 Update `openspec/specs/README.md` to use the generated overview contract and refresh the rendered block.
- [x] 1.5 Wire the overview validation into the existing policy and OpenSpec toolchain probe surfaces.
- [x] 1.6 Add or update focused unit tests for the taxonomy helper, sync/check scripts, and probe or policy integration.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted OpenSpec validation, repo-local checks, and focused unit tests.
- [x] 2.2 Update task status and evidence after verification.
