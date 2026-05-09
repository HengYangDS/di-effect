# Delta: Pipeline IR

## ADDED Requirements

### Requirement: Execution IR Separates Worker Fabrics From External Orchestrator Exports

The repository MUST keep execution-ready worker inputs separate from external DAG or asset export
payloads so durable execution shells remain replaceable without redefining capability pipeline
adapters.

#### Scenario: Temporal runtime consumes execution-oriented worker inputs

- GIVEN a governed repo-system transition is prepared for Temporal execution
- WHEN the runtime lowers the transition into executable inputs
- THEN that lowering MUST produce execution-oriented worker inputs plus Chronicle-ready context
- AND it MUST NOT rely on an Airflow, Dagster, Prefect, or DolphinScheduler export payload as the
  canonical runtime contract

#### Scenario: external orchestrator adapters compile from pipeline graph projections

- GIVEN a capability workflow is exported to Airflow, Dagster, Prefect, or DolphinScheduler
- WHEN the adapter compiles the workflow
- THEN it MUST consume `PipelineSpec` graph projections or other adapter-facing pipeline IR
- AND it MUST NOT require the repo-kernel execution worker contract to exist first

#### Scenario: a future Argo shell preserves the same execution seam

- GIVEN maintainers replace or supplement the current durable worker shell with Argo Workflows
- WHEN the new shell is wired into governed transition execution
- THEN it MUST consume the same execution-level contract boundary that Temporal uses
- AND Chronicle ownership MUST remain stable across the shell change
