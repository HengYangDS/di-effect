# Proposal

## Why

The examples' Dagster code location, `examples/data_platform/stacks/dagster/repository.py`, does not
load in Dagster. The Dagster projection builds the event sensor of an event-triggered pipeline with
both `job` and `job_name`, and Dagster's `SensorDefinition` accepts exactly one of `job`, `jobs`,
`job_name` and `asset_selection`. Dagster 1.13.32, the locked release, refuses the definition with
`DagsterInvalidDefinitionError`, so no job of the location can be loaded or scheduled, the hot
path's sensor included.

The defect passed every gate because no proof environment holds Dagster: the projection's unit tests
replace `SensorDefinition` with a double that accepts both arguments. The archive lake's first phase
is accepted by a week of daily runs that Dagster schedules from this code location, so the phase
cannot be accepted until the location loads.

## What Changes

- The Dagster projection gives an event sensor its job once, as `job`, the way it already gives a
  schedule its job.
- The repository's `test` dependency group gains the orchestration package's `dagster` extra, so the
  behaviour proof loads the examples' code location in the real library and a definition that
  Dagster refuses fails the proof.
- A unit test asserts that the sensor names its job once, and an integration test loads the code
  location in Dagster and lists its jobs, schedules and sensors.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pipeline-ir`: a projection's definitions must be accepted by the provider's own SDK, and the
  proof must load them in that SDK rather than in a double alone.

## Impact

- `packages/di-effect-orchestration`: one argument removed from the event sensor's construction in
  `platforms/dagster.py`.
- `tests/unit/di_effect_orchestration/test_dagster_adapter.py` and a new
  `tests/integration/examples/test_dagster_code_location.py`.
- `pyproject.toml` and `uv.lock`: the `test` group lists `di-effect-orchestration[dagster]`. The lock
  already resolves Dagster for that extra, so no package or version is added; the behaviour proof's
  environment installs Dagster and its dependencies from it.
- No public API is changed or removed. Breaking changes: none.
- Out of scope: the other provider projections, whose SDKs stay out of the proof environment; the
  hot path's placeholder steps; and the archive lake's week of runs, whose environment the owner
  chooses.
