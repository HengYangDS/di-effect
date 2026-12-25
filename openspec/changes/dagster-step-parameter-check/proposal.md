# Proposal: Dagster Projection Refuses a Step Whose Callable Cannot Take Its Inputs

## Why

The Dagster job projection builds one op per compiled task and calls the step callable with the
task's inputs as positional arguments. Nothing checks, when the job is built, that the callable
can accept them. A compute step with no positional parameter (for example the archive, research
and hot-path example steps, whose functions take no parameter while declaring one or two inputs)
therefore builds a job that fails only when Dagster runs the op. On 2026-12-25 the owner asked
that the Dagster projection refuse such steps at build time.

## What Changes

- `DagsterAdapter` job and definitions builds refuse with `ValueError`, naming the step, when a
  compute step's callable cannot be called with the step's compiled inputs as positional
  arguments. A callable with an extra defaulted parameter, with variable positional arguments,
  or whose signature cannot be read is left accepted; source and sink steps are not called by
  the op and are not checked.
- The example steps that declare inputs with a zero-parameter function accept their input, so
  the examples' Dagster code location still builds: the archive reconcile step, the research bar
  factor step, and the hot-path SLA monitor and health score steps.
- Tests cover the refusal and the accepted forms, and the existing Dagster fixtures that build a
  job give their step a parameter for its input.
- A `pipeline-ir` requirement records the refusal, its accepted forms and its scenarios.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pipeline-ir`: add the requirement that a Dagster job or definitions build refuses a compute
  step whose callable cannot take its compiled inputs positionally.

## Impact

- `packages/di-effect-orchestration/src/di_effect_orchestration/platforms/dagster.py`
- `examples/data_platform/archive/pipeline.py`, `examples/data_platform/research/pipeline.py`,
  `examples/data_platform/hot_path/pipeline.py`
- `tests/unit/di_effect_orchestration/test_dagster_adapter.py`
- `openspec/specs/pipeline-ir/spec.md` (through the Change's spec delta)
- No dependency, configuration or other provider adapter changes.
