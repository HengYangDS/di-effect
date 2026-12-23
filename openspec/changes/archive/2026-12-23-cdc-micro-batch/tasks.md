# Tasks

## 1. Micro-batch step

- [x] 1.1 Add `run_micro_batch` and `MicroBatch` in `di_effect_data.cdc.micro_batch` with forward-only checkpoint and watermark and the late policy against the previous watermark. Done when the unit tests pass.
- [x] 1.2 Document `run_micro_batch` in the PIT CDC foundations guide. Done when the docs gates pass.

## 2. Specs and verification

- [x] 2.1 Write the `data-platform` delta adding the CDC micro-batch requirement and acceptance tests. Done when `openspec validate` passes.
- [x] 2.2 Run the CDC tests, Ruff and the docs gates. Done when all pass.
