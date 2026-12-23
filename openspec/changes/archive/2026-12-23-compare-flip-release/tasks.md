# Tasks

## 1. Thresholds and release

- [x] 1.1 Validate optional `gate.flip_threshold` and `gate.large_batch_threshold` as non-negative integers in `validate_dataset_contract`.
- [x] 1.2 Add `release` to `compare_sources` and `CompareResult.release`; apply the contract's thresholds to the flips and the change set and let a named release cover them. Done when the compare tests pass.
- [x] 1.3 Update the domain and contract guide. Done when the docs gates pass.

## 2. Specs and verification

- [x] 2.1 Write the `data-platform` delta restating the flip guard requirement with the new scenarios and acceptance tests.
- [x] 2.2 Run the contract tests, Ruff and the docs gates. Done when all pass.
