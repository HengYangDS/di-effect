# Tasks: Remove Python Package Metadata Upper Bounds

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-07-13

---

## Preparation

- [x] 0.1 Route package support metadata and matrix evidence to runtime-readiness.
- [x] 0.2 Validate proposal, design, and runtime-readiness delta before implementation.

## Implementation

- [x] 1.1 Add failing epoch/readiness tests for unbounded metadata acceptance and any upper-bound
  rejection.
- [x] 1.2 Change root and workspace package metadata to requires-python = ">=3.12".
- [x] 1.3 Remove repository-wide root dev-requirement ceilings, retain active dependency-specific
  markers, and regenerate the requirements projection.
- [x] 1.4 Update epoch readiness reporting while preserving the Python 3.14 verification maximum.

## Validation and Closure

- [x] 2.1 Run focused tests, requirements check, metadata scan, and Python 3.12/3.13/3.14 matrix.
- [x] 2.2 Validate, archive, and close out through the repository-native local task workflow.
