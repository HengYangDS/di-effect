# Design: Dagster Projection Refuses a Step Whose Callable Cannot Take Its Inputs

## Context

`_build_dagster_job` in `di_effect_orchestration.platforms.dagster` builds one Dagster op per
compiled task. Its `_run_op` collects the op's inputs in `task.inputs` order and calls
`step_fn(*ordered_inputs)` for a compute task, the same positional convention that
`run_pipeline_with_io` uses. `_build_dagster_definitions` calls `_build_dagster_job`, so both
the job and the definitions projection go through it.

A probe of the example pipelines the Dagster code location projects found four compute steps
whose callable takes no parameter while declaring one input (archive `reconcile_bars`, research
`derive_bar_factors`, hot path `hot_sla_monitor` and `hot_health_score`). They build today and
would raise `TypeError` when Dagster runs the op. The quant daily compute steps, the compare
publish step and the lake export step accept their inputs; the quant daily sink steps take no
parameter and are not called by the op.

## Goals / Non-Goals

**Goals.** Refuse a compute step at Dagster job or definitions build time when its callable
cannot be called with its compiled inputs as positional arguments, naming the step. Keep steps
whose callable has an extra defaulted parameter, accepts variable positional arguments, or whose
signature cannot be read. Fix the four example steps so the examples' code location still loads.

**Non-Goals.** Changing the positional-call convention, the other provider adapters, or the
pipeline spec validation.

## Decisions

- **The check binds the callable's signature against one placeholder per compiled input.**
  `inspect.signature(step_fn, annotation_format=Format.FORWARDREF).bind(*[None] * len(task.inputs))`
  refuses too few or too many positional parameters, a missing required parameter, and a
  required keyword-only parameter in one test; it accepts an extra defaulted parameter and
  `*args`. A callable whose signature raises `TypeError` or `ValueError` is left as before, the
  same rule as `signature_parameters` and `supported_kwargs`.
- **Only compute steps are checked.** The op returns its payload without calling `step_fn` for a
  source or sink task, so its parameters cannot mismatch a call.
- **The refusal is `ValueError`.** The message names the step, the input count and names, and
  the binding error. It is raised before any op is built, so a refused job builds no partial
  graph.
- **The example steps take their input as an optional parameter.** `archive`, `research` and
  hot path follow the compare example (`def _publish_daily_bars(_landed: object = None)`): the
  parameter is unused, so it is optional and named with a leading underscore.

## Risks / Trade-offs

- A step with a `Param`-marked extra parameter and no value for it is refused now, because the
  Dagster op cannot supply it positionally; such a pipeline was already failing at run time.
- Examples that previously built a job their callable could not run now fail the build until
  their callable accepts the input; the four found are fixed in this Change.

## Open questions

None.
