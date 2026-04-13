# Tasks: converge-governance-kernel-pivots

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-04-13

______________________________________________________________________

## Completed Work

- Progress: 9/9 completed
- State: implementing

______________________________________________________________________

## 1. Metadata and Exception Convergence

- [x] Verify `pivots.toml` contains all metadata from `profile.toml`. (Progress: 100%)
- [x] Integrate `exceptions.toml` content into `pivots.toml` waivers. (Progress: 100%)

## 2. Logic Refactor and Residue Erasure

- [x] Refactor `support.py`: Update `load_governance_kernel_exceptions()` to use `pivots.toml`. (Progress: 100%)
- [x] Refactor `pivots.py`: Align `load_governance_kernel_pivots()` with the new SSOT source. (Progress: 100%)
- [x] Cleanup: Move `profile.toml` and `exceptions.toml` to `system/archive/`. (Progress: 100%)
- [x] Documentation: Update `system/README.md` for single-truth architecture. (Progress: 100%)

## 3. Validation and Alignment

- [x] Fix `pydoclint` violations in updated files. (Progress: 100%)
- [x] Verify `scripts.checks.check_governance_kernel_bootstrap` passes. (Progress: 100%)
- [x] Verify full policy suite (fast mode) passes. (Progress: 100%)
