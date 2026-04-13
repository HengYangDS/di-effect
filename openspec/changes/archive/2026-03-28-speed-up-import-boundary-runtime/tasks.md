# Tasks: Speed up import boundary runtime

## Status

- State: archived
- Progress: 5/5 completed
- Last Updated: 2026-03-28

______________________________________________________________________

## Completed Work

______________________________________________________________________

## 1. Change Preparation

- [x] 1.1 Route the performance invariant to `proof-lane-execution` and record scope boundaries.
- [x] 1.2 Add proposal, design, and delta spec artifacts for the runtime change.

______________________________________________________________________

## 2. Implementation

- [x] 2.1 Make `check_import_boundary_contracts.py` honor the shared changed-files manifest without
  changing default full-scan semantics.
- [x] 2.2 Collapse duplicate import-boundary parsing into one pass and keep repo-backed file
  discovery as a safe full-mode accelerator.

______________________________________________________________________

## 3. Verification

- [x] 3.1 Run targeted pytest, Ruff, direct timing, and policy validation for the updated runtime.
