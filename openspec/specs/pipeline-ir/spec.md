# pipeline-ir Specification

## Purpose

Pipeline intermediate representation and compiled orchestration semantics. This capability owns the
engine-agnostic path from authored pipeline definitions through deterministic IR, audit envelopes,
compiled sources, adapter projections, and evidence links before any backend-specific payload or
external orchestrator becomes involved.

---

## Requirements

### Requirement: Deterministic Pipeline Encoding

The Pipeline IR MUST use a stable encoding format (e.g., JSON or Protobuf) that ensures bit-for-bit
identity for identical pipeline semantics.

#### Scenario: Stable Hashing

- **GIVEN** a pipeline definition
- **WHEN** encoded into IR multiple times with identical inputs
- **THEN** the resulting CAS hash MUST be identical.
- Acceptance:
  tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_build_pipeline_ir_is_deterministic,
  tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_write_cas_json_is_deterministic

### Requirement: Mandatory Audit Envelope

Every IR emission MUST return an audit envelope that holds `pipeline.ir.hash`, the CAS hash of the
stored pipeline IR, `policy.profile` and `policy.registry.version`; `query.ir.logical.hash` when a
logical query IR is stored; and `release.version` and `run_id` when the pipeline carries them. A
caller MUST NOT be able to add or replace a key.

#### Scenario: Audit Trail Generation

- **GIVEN** a pipeline spec
- **WHEN** its IR is emitted twice
- **THEN** both envelopes MUST hold the same `pipeline.ir.hash`
- **AND** it MUST equal the CAS hash under which the pipeline IR payload is stored
- Acceptance:
  tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_emit_pipeline_ir_binds_one_digest

#### Scenario: the envelope holds only the keys that the emitter writes

- **GIVEN** a pipeline spec with no SQL step, no `release.version` and no run context
- **WHEN** its IR is emitted
- **THEN** the envelope MUST hold `pipeline.ir.hash`, `policy.profile` and `policy.registry.version`
  and no other key
- Acceptance:
  tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_emit_pipeline_ir_envelope_holds_only_written_keys,
  tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_emit_pipeline_ir_takes_no_caller_keys

#### Scenario: the envelope carries the release and run identity

- **GIVEN** a pipeline spec that carries `release.version` and a run context
- **WHEN** its IR is emitted
- **THEN** the envelope MUST hold that `release.version` and that `run_id`
- Acceptance:
  tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_the_envelope_carries_the_release_and_run_identity

### Requirement: External Orchestrator Adapters Compile Through One Canonical Plan

Adapter-facing external orchestrator exports MUST compile through one canonical orchestration plan
that is derived from deterministic `PipelineSpec` graph projections, resolved metadata, trigger
classification, lineage bindings, governance fields, and normalized runtime context.

#### Scenario: provider exports reuse one semantic compilation pass

- GIVEN a capability workflow is exported to Airflow, Dagster, Prefect, or DolphinScheduler
- WHEN an adapter prepares the export
- THEN it MUST first build one canonical orchestration compilation plan from the adapter-facing
  pipeline projection surface
- AND schedule, event-trigger, lineage, governance, and task-policy semantics MUST be resolved from
  that shared plan instead of being re-derived independently in each provider surface
- AND deterministic `order`, `edges`, and `roots` MUST remain stable across all provider exports
- Acceptance:
  tests/unit/di_effect_orchestration/test_adapter_contracts.py::test_adapters_export_precompiled_source_without_recompile,
  tests/unit/di_effect_orchestration/test_compiled_source_models.py::test_compile_orchestration_plan_materializes_provider_policy_facets,
  tests/unit/di_effect_orchestration/test_adapter_contracts.py::test_every_provider_export_keeps_the_compiled_order,
  tests/unit/di_effect_orchestration/test_export_boundaries.py::test_platform_adapters_do_not_define_provider_policy_mapping_helpers

#### Scenario: tool surfaces reuse the canonical adapter projection

- GIVEN a command, example or test needs an Airflow DAG, Dagster job or definitions object, Prefect
  flow, or DolphinScheduler process-definition payload
- WHEN it compiles the provider artifact
- THEN it MUST reuse the canonical adapter-owned orchestration plan and projection path
- AND it SHOULD first materialize a `CompiledOrchestrationSource` or projection bundle before
  provider projection begins
- AND concrete platform adapter `export()` surfaces MUST consume the compiled source rather than
  recompiling raw `PipelineSpec` inputs implicitly
- AND it MUST NOT keep a separate provider-native graph or flow compiler that bypasses the adapter
  contract for the same `PipelineSpec`
- Acceptance:
  tests/unit/di_effect_orchestration/test_export_boundaries.py::test_platform_adapters_do_not_import_pipeline_spec,
  tests/unit/di_effect_orchestration/test_export_boundaries.py::test_compiled_source_model_does_not_import_pipeline_spec,
  tests/unit/di_effect_orchestration/test_projection_bundle.py::test_build_projection_bundle_rejects_raw_spec_input

#### Scenario: adapter-internal payload assembly does not become a second public compiler

- GIVEN provider projections need deterministic dict payloads for testing or export assembly
- WHEN payload serialization happens
- THEN `build_export_payload()` MUST remain an adapter-internal primitive over the canonical
  compiled source
- AND provider-shaped dict exports MUST read compiled provider-policy facets from the canonical plan
  or task models rather than re-deriving metadata mappings inside each platform adapter
- AND external callers MUST use `compile_orchestration_source()`, `build_projection_bundle()` over a
  precompiled source, or a concrete adapter rather than bypassing the compile boundary with ad hoc
  payload assembly
- Acceptance:
  tests/unit/di_effect_orchestration/test_export_boundaries.py::test_build_export_payload_is_private_runtime_primitive,
  tests/unit/di_effect_orchestration/test_adapter_contracts.py::test_adapters_reject_raw_pipeline_specs_for_export,
  tests/unit/di_effect_orchestration/test_adapter_contracts.py::test_adapters_read_task_policy_from_the_compiled_plan,
  tests/unit/di_effect_orchestration/test_export_boundaries.py::test_platform_adapters_do_not_define_provider_policy_mapping_helpers

#### Scenario: provider facts stay single-sourced

- GIVEN Airflow, Dagster, Prefect, or DolphinScheduler provider metadata is needed by adapters or
  optional dependencies
- WHEN those surfaces need provider ids, supported versions, export formats, capabilities, or
  metadata-to-policy bindings
- THEN they MUST read or validate against the canonical orchestration provider registry
- AND platform adapters MUST NOT carry separate manifest capability or export-format facts that
  drift from that registry
- AND optional dependency probes and export-format validation MUST be derived through
  registry-backed provider dependency or projection seams rather than provider-local adapter globals
- Acceptance:
  tests/unit/di_effect_orchestration/test_provider_registry.py::test_provider_manifest_is_assembled_from_registry_descriptor,
  tests/unit/di_effect_orchestration/test_provider_registry.py::test_platform_adapters_do_not_redeclare_provider_manifest_facts,
  tests/unit/di_effect_orchestration/test_provider_registry.py::test_provider_export_format_resolution_is_registry_backed,
  tests/unit/di_effect_orchestration/test_provider_registry.py::test_provider_registry_is_pyproject_optional_dependency_authority

### Requirement: Capability Rail Uses Compiler-Led IR And Evidence As The Reference Path

Capability implementations MUST use compiler-led IR, stable artifacts, and evidence envelopes as the
reference path when moving from authored capability specs to adapter or worker execution.

#### Scenario: capability execution has an inspectable lowering path

- GIVEN a capability author declares a pipeline or future capability spec
- WHEN the capability is compiled for local execution, external projection, or proof
- THEN the compiled output MUST expose a stable intermediate artifact or compiled source
- AND the execution/projection path MUST preserve enough evidence to prove what was run or emitted
- AND vendor-specific output MUST remain downstream from the compiled artifact
- Acceptance: tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_compile_pipeline_attaches_ir,
  tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_emit_pipeline_ir_builds_envelope,
  tests/unit/di_effect_orchestration/test_adapter_contracts.py::test_adapters_export_precompiled_source_without_recompile

#### Scenario: data pipeline IR remains the current proof point

- GIVEN a pipeline spec is authored
- WHEN it is compiled into an orchestration source and projected to a provider
- THEN the compiled source's plan MUST carry the IR envelope and CAS hash produced from that spec
- AND the provider export payload MUST carry that same envelope and hash
- AND vendor-specific output MUST remain downstream from that compiled source
- Acceptance:
  tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_emit_pipeline_ir_binds_one_digest,
  tests/unit/di_effect_orchestration/test_export_payloads.py::test_build_export_payload_includes_ir_artifacts,
  tests/unit/di_effect_orchestration/test_adapter_contracts.py::test_adapters_export_precompiled_source_without_recompile

### Requirement: Platform Projections Express Provider-Native Semantics

Platform projections built from the canonical orchestration plan MUST express each provider's own
scheduling and definition semantics and MUST remain optional artifacts derived from that plan. No
projection MUST become the source from which the plan or another projection is derived.

#### Scenario: each provider projection is derived from the shared plan

- GIVEN a canonical orchestration plan is projected into one external orchestrator
- WHEN the provider artifact is emitted
- THEN an Airflow projection MUST express DAG or asset-aware schedule semantics, a Dagster
  projection job, definition or asset semantics, a Prefect projection flow or deployment semantics,
  and a DolphinScheduler projection workflow-definition or API payload semantics
- AND each projection MUST be derived from the shared plan alone
- Acceptance:
  tests/unit/di_effect_orchestration/test_airflow_adapter.py::test_airflow_adapter_export_parity,
  tests/unit/di_effect_orchestration/test_dagster_adapter.py::test_dagster_adapter_export_parity,
  tests/unit/di_effect_orchestration/test_prefect_adapter.py::test_prefect_adapter_export_parity,
  tests/unit/di_effect_orchestration/test_airflow_adapter.py::test_airflow_adapter_projects_the_plan_schedule,
  tests/unit/di_effect_orchestration/test_dagster_adapter.py::test_build_dagster_definitions_with_stubbed_module,
  tests/unit/di_effect_orchestration/test_prefect_adapter.py::test_prefect_adapter_deployment_export,
  tests/unit/di_effect_orchestration/test_dolphinscheduler_adapter.py::test_dolphinscheduler_adapter_definition_export,
  tests/unit/di_effect_orchestration/test_projection_bundle.py::test_build_projection_bundle_projects_one_precompiled_source_to_many_adapters,
  tests/unit/di_effect_orchestration/test_export_boundaries.py::test_platform_adapters_do_not_import_pipeline_spec

### Requirement: A Dagster Projection Loads In Dagster

The definitions that the Dagster projection emits SHALL be accepted by the locked Dagster release:
an event sensor MUST name its job exactly once, and the examples' Dagster code location MUST load
with every job, schedule and sensor that its projections declare. The proof MUST load that code
location in Dagster itself, not only through a double of its SDK.

#### Scenario: The code location loads with its sensor

- **WHEN** the examples' Dagster code location is imported with the locked Dagster release installed
- **THEN** it loads without a definition error, and its definitions list the hot path's event
  sensor, the archive's export and reconcile jobs and the daily schedules
- Acceptance:
  tests/integration/examples/test_dagster_code_location.py::test_the_code_location_loads_with_its_jobs_schedules_and_sensor

#### Scenario: A sensor names its job once

- **WHEN** an event-triggered pipeline is projected into Dagster definitions
- **THEN** its sensor is given the projected job as its one target and no job name beside it
- Acceptance:
  tests/unit/di_effect_orchestration/test_dagster_adapter.py::test_build_dagster_definitions_projects_event_sensor

### Requirement: Dagster Loads The Examples' Code Location Without An Attribute

The examples' Dagster code location SHALL load through Dagster's own loader when a workspace names
its module without an attribute, and the proof MUST load it that way rather than only checking an
object handed to Dagster.

#### Scenario: Dagster loads the module without an attribute

- **WHEN** Dagster's own validation command loads the examples' Dagster module as a code location
  without naming an attribute
- **THEN** it finds exactly one definitions object in the module and reports the code location as
  valid
- Acceptance:
  tests/integration/examples/test_dagster_code_location.py::test_dagster_loads_the_module_as_a_code_location_without_an_attribute

### Requirement: Orchestration IR declares the kit-owned graph

The kit MUST declare the orchestration IR: `AssetDecl`, `Cut`, `Check`, `LatePolicy`, `Resource`
and `Backfill`, each validated and immutable. A compiled orchestration plan MUST carry the
declarations read from metadata, and an invalid declaration MUST be refused. A quarantine late
policy MUST require a window.

#### Scenario: A compiled plan carries the declarations

- GIVEN a pipeline with a dataset id, partition key, resource, quality checks, backfill budget and
  a quarantined late policy
- WHEN the orchestration plan is compiled
- THEN the plan MUST carry the asset declaration, the backfill and the cut type, and each task MUST
  carry its resource, late policy and checks
- AND the plan and task payloads MUST include them
- Acceptance:
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_compilation_carries_the_declarations_and_payload,
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_quality_metadata_declares_blocking_dqc_checks

#### Scenario: Declarations came from metadata

- GIVEN resource, asset, backfill, late policy and check metadata
- WHEN the declarations are read
- THEN each field MUST come from its declared key and absent keys MUST leave no declaration or the
  documented default
- Acceptance:
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_resource_reads_metadata_and_projects_cpu_memory_queue_priority_identity,
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_late_policy_defaults_to_reprocess_and_quarantine_requires_a_window,
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_asset_declaration_validates_identity_and_reads_metadata,
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_backfill_reads_budget_and_concurrency_from_metadata

#### Scenario: An invalid declaration is refused

- GIVEN a non-positive cpu, memory or budget, a non-identifier queue, a bad service account, an
  unknown check class or late policy, or a quarantine policy without a window
- WHEN the declaration is built
- THEN it MUST be refused with a value error
- Acceptance:
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_resource_refuses_invalid_values,
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_check_declaration_validates_class_timeout_and_blocking

#### Scenario: The cut is the run manifest cut

- GIVEN the orchestration IR
- WHEN `Cut` is imported
- THEN it MUST be the run manifest's cut type
- Acceptance:
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_cut_is_the_lake_manifest_cut

### Requirement: Resources reach the partition Pod

`resource.cpu`, `resource.memory_mb`, `resource.queue`, `resource.priority` and
`resource.service_account` MUST reach the partition Pod: requests and limits MUST equal the
declared cpu and memory, the service account, priority class and Kueue LocalQueue label MUST be
the declared ones, and the engine memory limit MUST NOT exceed the Pod limit and MUST reach the
container. A Pod without a service account MUST be refused. Dagster run tags MUST carry cpu and
memory.

#### Scenario: A partition Pod carries requests, limits and a service account

- GIVEN a resource with cpu, memory, queue, priority and a service account
- WHEN the Pod manifest is built
- THEN its container requests and limits MUST equal the resource, its service account and priority
  class MUST be the declared ones, and its queue label MUST be the declared queue
- Acceptance:
  tests/unit/di_effect_orchestration/test_kubernetes_shell.py::test_a_partition_pod_carries_requests_limits_and_a_service_account

#### Scenario: An anonymous Pod or an oversized engine limit is refused

- GIVEN a resource without a service account, or an engine memory limit above the Pod memory limit
- WHEN the Pod manifest is built
- THEN it MUST be refused
- Acceptance:
  tests/unit/di_effect_orchestration/test_kubernetes_shell.py::test_a_pod_refuses_a_missing_service_account_or_an_oversized_engine_limit

#### Scenario: Dagster run tags carry the resource

- GIVEN metadata with cpu, memory, service account, priority and a queue
- WHEN provider policies are compiled
- THEN Dagster's run tags MUST carry cpu, memory, service account and priority beside the queue
- Acceptance:
  tests/unit/di_effect_orchestration/test_provider_policies.py::test_compile_provider_policies_projects_supported_provider_facets

### Requirement: Backfill stays in budget

`backfill.budget_core_hours` MUST bound a backfill's CPU core-hours; `backfill.max_runs` is
concurrency and MUST NOT act as the budget. A backfill plan MUST select partitions in declared
order while `resource.cpu * estimate_hours` fits the budget and defer the rest; a partition that
would exceed the budget MUST NOT be selected. A repeated partition or non-positive budget or
estimate MUST be refused.

#### Scenario: The plan stays inside the budget

- GIVEN three partitions, a resource cpu, an estimate per partition and a budget
- WHEN the backfill is planned
- THEN the selected partitions MUST fit the budget in declared order and the rest MUST be deferred
- Acceptance:
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_plan_backfill_stays_in_budget_and_defers_the_rest

#### Scenario: A partition that would overspend is never selected

- GIVEN a partition whose cost exceeds the budget, or a bad estimate or repeated partition
- WHEN the backfill is planned
- THEN the partition MUST be deferred, or the plan MUST be refused
- Acceptance:
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_plan_backfill_refuses_bad_input_and_never_overspends

### Requirement: One export pipeline runs on a real orchestrator

A compiled export pipeline MUST run on the Dagster execution engine through the Dagster adapter:
the job MUST execute its tasks and write the exported partition, and the Pod manifest and backfill
plan MUST come from the same compiled task.

#### Scenario: An export pipeline runs on Dagster

- GIVEN a compiled two-step export pipeline with a resource, checks and a backfill budget
- WHEN its Dagster job runs on the Dagster engine
- THEN the run MUST succeed, the partition file MUST be written, and its Pod manifest and backfill
  plan MUST be derived from the compiled task
- Acceptance:
  tests/unit/di_effect_orchestration/test_dagster_export_run.py::test_one_export_pipeline_runs_on_dagster_with_a_partition_pod_and_budget

### Requirement: Dagster Refuses A Step Whose Callable Cannot Take Its Inputs

A Dagster job or definitions build MUST refuse with `ValueError`, naming the step, when a compute
step's callable cannot be called with the step's compiled inputs as positional arguments. A
callable with an extra defaulted parameter, with variable positional arguments, or whose
signature cannot be read MUST be accepted, and source and sink steps MUST NOT be checked.

#### Scenario: a compute step whose callable cannot take its input is refused at build time

- GIVEN a compiled pipeline whose compute step declares an input and whose callable takes no
  positional parameter
- WHEN its Dagster job is built
- THEN the build MUST raise `ValueError` naming the step
- Acceptance:
  tests/unit/di_effect_orchestration/test_dagster_step_parameters.py::test_build_dagster_job_refuses_a_step_whose_callable_cannot_take_its_inputs

#### Scenario: optional and variable parameters are accepted

- GIVEN compute steps whose callables take their input, an extra defaulted parameter, or
  variable positional arguments, and a sink step whose callable takes no parameter
- WHEN their Dagster jobs are built
- THEN the build MUST succeed
- Acceptance:
  tests/unit/di_effect_orchestration/test_dagster_step_parameters.py::test_build_dagster_job_accepts_steps_that_can_take_their_inputs
