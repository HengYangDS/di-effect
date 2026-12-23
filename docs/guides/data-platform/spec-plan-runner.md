---
subject: di-effect:guides:data-platform:spec-plan-runner
role: reference
state: canonical
relations:
  part_of: README.md
---

# Spec Plan Runner

Every data-platform run goes through one protocol: a spec is declared, compiled into a plan, and the
plan is run or projected. The protocol lives in `di-effect-core`
(`di_effect_core.compiler.spec_plan`: `SpecCompiler`, `PlanRunner`, `compile_spec`, `run_plan`);
`PipelineCompiler` and `PipelineRunner` in `di-effect-data` implement it for pipelines.

```mermaid
flowchart LR
  DSL["DSL helpers"] --> Spec["PipelineSpec"]
  Spec -->|compile_spec| Plan["PipelinePlan"]
  Plan -->|run_plan| Runner["PipelineRunner"]
  Runner --> Injector["Injector.run"]
  Injector --> Result["Result per step"]
  Spec -.validate.-> Policy["Policy registry"]
  Plan -.ir.-> IR["Pipeline IR"]
```

---

## Artifacts

| Concept           | Artifact                                          | Code                                                                                                                                                                                                                   |
| ----------------- | ------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Spec              | `PipelineSpec`, `StepSpec`                        | [pipeline/spec/core.py](../../../packages/di-effect-data/src/di_effect_data/pipeline/spec/core.py); [DSL Core](dsl.md); [DR-0034](../../decisions/dr-0034-pipeline-dsl-specification.md)                               |
| Plan              | `PipelinePlan`, `PipelineCompiler.compile_spec`   | [pipeline/plan/compiled.py](../../../packages/di-effect-data/src/di_effect_data/pipeline/plan/compiled.py), [pipeline/plan/compiler.py](../../../packages/di-effect-data/src/di_effect_data/pipeline/plan/compiler.py) |
| Runner            | `PipelineRunner.run_plan`, `run_pipeline_locally` | [pipeline/plan/runner.py](../../../packages/di-effect-data/src/di_effect_data/pipeline/plan/runner.py), [compiler/spec_plan.py](../../../packages/di-effect-core/src/di_effect_core/compiler/spec_plan.py)             |
| Metadata policy   | keys, scopes, types and validation profiles       | [pkgdata/policy/registry.toml](../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml)                                                                                                       |
| Policy validation | `validate_metadata`, `PolicyEngine`               | [metadata/validation/workflow.py](../../../packages/di-effect-data/src/di_effect_data/metadata/validation/workflow.py), [policy/engine.py](../../../packages/di-effect-core/src/di_effect_core/policy/engine.py)       |
| Orchestrator      | projections of the compiled pipeline              | [Orchestration Adapters](adapters.md)                                                                                                                                                                                  |
| Run context       | `RunContext`, `AdapterContext`                    | [runtime/context.py](../../../packages/di-effect-data/src/di_effect_data/runtime/context.py)                                                                                                                           |
| Pipeline IR       | `emit_pipeline_ir`                                | [IR Execution Architecture](ir-execution-architecture.md)                                                                                                                                                              |

---

## Compile Rules

`PipelineCompiler.compile_spec` does three things in order:

1. It calls `spec.assert_valid(...)`. Any validation error raises `ValueError` before anything else
   happens. [DSL Core](dsl.md) lists the checks and what `strict` changes.
1. It emits the pipeline IR with `emit_pipeline_ir`. A failure there raises
   `RuntimeError("IR emission failed")`.
1. It wraps each step as a `Computation` and returns a `PipelinePlan` with `spec`, `computations`,
   `order`, `edges` and `ir`.

The order is fixed by the spec, not by the compiler:

- Explicit edges and the edges inferred from `inputs`/`outputs` are merged, deduplicated and sorted
  when the spec is built.
- `order` is a topological sort of the steps over those edges. A cycle is a validation error.
- Step metadata overrides pipeline metadata key by key; there is no deep merge.

`compile_pipeline(spec, ...)` uses the default compiler, and `validate_spec(spec, ...)` returns only
the order.

---

## Run Rules

- `PipelineRunner.run_plan(plan, overrides, injector=...)` runs each computation in `plan.order`
  through `Injector.run` and returns a mapping from step name to `Result`. Each step receives only
  the overrides its signature accepts.
- `run_pipeline_locally(spec, overrides, ...)` compiles and runs in one call.
- A local run executes steps in this process. An orchestrator does not go through the runner: it
  receives a projection of a separately compiled orchestration source. See
  [Orchestration Adapters](adapters.md).

A runnable example of the three stages is
[`examples/pipeline_dsl/spec_plan_runner.py`](../../../examples/pipeline_dsl/spec_plan_runner.py).
