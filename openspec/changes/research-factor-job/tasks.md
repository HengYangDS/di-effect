# Tasks

## 1. The storage modules

- [x] 1.1 Add `run_ducklake_transaction` and its result type to
      `packages/di-effect-data/src/di_effect_data/io/storage/ducklake.py`. Verify: unit tests in
      `tests/unit/di_effect_data/io/storage/test_ducklake_storage.py` show one attempt on success,
      a second attempt after a refused commit, rollback and propagation on any other failure, and
      `DuckLakeError` naming the attempts when every commit is refused.
- [x] 1.2 Add `replace_ducklake_partitions` to the same module. Verify: unit tests show the
      refusal of a row outside the named values, a parameterised delete, then one append.
- [x] 1.3 Make reconciliation's per-partition check public as `partition_finding` in
      `packages/di-effect-data/src/di_effect_data/io/storage/archive/reconcile.py`. Verify: the
      archive's unit and integration tests pass unchanged.

## 2. The research job

- [x] 2.1 Add `examples/data_platform/research/` with the job's settings, its work and its pipeline
      spec, and project it into the examples' Dagster code location. Verify: the code location
      tests in `tests/integration/examples/test_dagster_code_location.py` and
      `tests/unit/examples/test_stack_code_locations.py` list the job and its schedule.
- [x] 2.2 Register the example in `examples/example_catalog.py`, regenerate the catalog tables, and
      describe it in its README. Verify: the example index tests pass.
- [x] 2.3 Add `tests/unit/examples/test_research_pipelines.py` for the settings, the schedule and the
      refusals that need no catalog. Verify: it passes.
- [x] 2.4 Add `tests/integration/examples/test_research_factor_job.py` covering D7. Verify: it
      passes against a Postgres-backed catalog, fails when the job appends instead of replacing,
      and is skipped without a catalog.

## 3. Documentation

- [x] 3.1 Add the two operations and a section on the job to
      `docs/guides/data-platform/ducklake-research-zone.md`. Verify: the documentation gates pass.

## 4. Gates

- [x] 4.1 Run the repository's full proof through ETHOS on the final commit and verify every gate
      passes.
- [x] 4.2 Run the official `openspec validate research-factor-job --strict` and verify it passes.
