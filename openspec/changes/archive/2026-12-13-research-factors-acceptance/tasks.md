# Tasks

## 1. The requirement and its scenarios

- [x] 1.1 Write the delta with all five requirements restated whole, every scenario carrying its `- Acceptance:` line from the design's map. Completion: `openspec validate research-factors-acceptance --strict` passes.
- [x] 1.2 Add `research-factors` to `BOUND` in `tests/unit/repository/test_spec_acceptance.py`. Completion: the specification-acceptance tests pass with the new capability bound.

## 2. The test that falsifies the unobserved clause

- [x] 2.1 `test_the_research_code_location_loads_without_the_job_settings` in `tests/integration/examples/test_dagster_code_location.py`: with the three job variables deleted, the repository imports and holds `research_bar_factors`; the factor schedule runs at `0 2 * * *` and later in the day than `archive_bars_reconcile_schedule` at `30 1 * * *`. Fails if the import reads a setting, the job or schedule is missing, or the factor run is moved before reconciliation.

## 3. Verification

- [x] 3.1 Mutation pass, one at a time, each reverted: the nine mutations of the design, each failing the test or tests the design names.
- [x] 3.2 `mise run fix` exits 0; `mise run check` passes its four sessions; `nox -s ducklake` runs every DuckLake test with none skipped.
- [x] 3.3 `openspec validate research-factors-acceptance --strict` and `openspec validate --specs --strict` pass.
- [x] 3.4 Answer the independent review: load the code location in a fresh interpreter with the settings removed (popping one module was not enough), add the step test to the missing-setting acceptance, assert the daily shape and the relation instead of the exact hour, and take the variable names from the pipeline's constants.
