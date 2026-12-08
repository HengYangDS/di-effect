# Tasks

## 1. The projection

- [x] 1.1 Build the event sensor in
      `packages/di-effect-orchestration/src/di_effect_orchestration/platforms/dagster.py` with `job`
      alone. Verify: the sensor's unit test in
      `tests/unit/di_effect_orchestration/test_dagster_adapter.py` asserts the job is set and no job
      name is passed, and fails on the former construction.

## 2. Dagster in the proof

- [x] 2.1 Add `di-effect-orchestration[dagster]` to the root `test` dependency group and relock.
      Verify: `uv lock --check` passes and the lock diff adds no package and moves no version.
- [x] 2.2 Add `tests/integration/examples/test_dagster_code_location.py`, which imports the
      examples' code location in Dagster and asserts its jobs, schedules and sensor. Verify: it
      passes, and fails with the definition error on the former construction.

## 3. Gates

- [x] 3.1 Run the repository's full proof through ETHOS on the final commit and verify every gate
      passes, the new integration test among those `behavior` runs.
- [x] 3.2 Run `uv run --frozen openspec validate dagster-event-sensor-job --strict` and verify it
      passes.
