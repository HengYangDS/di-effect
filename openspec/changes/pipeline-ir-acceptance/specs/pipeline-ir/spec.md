## REMOVED Requirements

### Requirement: Backend Role Membranes Guard Capability And Proof Backends

**Reason**: Both scenarios describe admissions this repository does not perform. The only role
membranes it records cover the data platform's selected frameworks — SeaTunnel, DolphinDB,
OpenMetadata and Polars — in `di_effect_data.platform.target_architecture`, bound under
`ir-governance`. No membrane is recorded for a proof graph, a workflow engine, or an agent platform,
and nothing measures a backend pilot before promotion. A judgment no test can refuse does not belong
in the accepted spec.

**Migration**: Backend admission beyond the data platform's frameworks stays a review decision,
recorded where the decision lands; the enforced membrane remains bound under `ir-governance`, and no
runtime rule changes with this removal.

## MODIFIED Requirements

### Requirement: Deterministic Pipeline Encoding

The Pipeline IR MUST use a stable encoding format (e.g., JSON or Protobuf) that ensures bit-for-bit
identity for identical pipeline semantics.

#### Scenario: Stable Hashing

- **GIVEN** a pipeline definition
- **WHEN** encoded into IR multiple times with identical inputs
- **THEN** the resulting CAS hash MUST be identical.
- Acceptance: tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_build_pipeline_ir_is_deterministic, tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_write_cas_json_is_deterministic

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
- Acceptance: tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_emit_pipeline_ir_binds_one_digest

#### Scenario: the envelope holds only the keys that the emitter writes

- **GIVEN** a pipeline spec with no SQL step, no `release.version` and no run context
- **WHEN** its IR is emitted
- **THEN** the envelope MUST hold `pipeline.ir.hash`, `policy.profile` and `policy.registry.version`
  and no other key
- Acceptance: tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_emit_pipeline_ir_envelope_holds_only_written_keys, tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_emit_pipeline_ir_takes_no_caller_keys

#### Scenario: the envelope carries the release and run identity

- **GIVEN** a pipeline spec that carries `release.version` and a run context
- **WHEN** its IR is emitted
- **THEN** the envelope MUST hold that `release.version` and that `run_id`
- Acceptance: tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_the_envelope_carries_the_release_and_run_identity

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
- Acceptance: tests/unit/di_effect_orchestration/test_adapter_contracts.py::test_adapters_export_precompiled_source_without_recompile, tests/unit/di_effect_orchestration/test_compiled_source_models.py::test_compile_orchestration_plan_materializes_provider_policy_facets, tests/unit/di_effect_orchestration/test_adapter_contracts.py::test_every_provider_export_keeps_the_compiled_order, tests/unit/di_effect_orchestration/test_export_boundaries.py::test_platform_adapters_do_not_define_provider_policy_mapping_helpers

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
- Acceptance: tests/unit/di_effect_orchestration/test_export_boundaries.py::test_platform_adapters_do_not_import_pipeline_spec, tests/unit/di_effect_orchestration/test_export_boundaries.py::test_compiled_source_model_does_not_import_pipeline_spec, tests/unit/di_effect_orchestration/test_projection_bundle.py::test_build_projection_bundle_rejects_raw_spec_input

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
- Acceptance: tests/unit/di_effect_orchestration/test_export_boundaries.py::test_build_export_payload_is_private_runtime_primitive, tests/unit/di_effect_orchestration/test_adapter_contracts.py::test_adapters_reject_raw_pipeline_specs_for_export, tests/unit/di_effect_orchestration/test_adapter_contracts.py::test_adapters_read_task_policy_from_the_compiled_plan, tests/unit/di_effect_orchestration/test_export_boundaries.py::test_platform_adapters_do_not_define_provider_policy_mapping_helpers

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
- Acceptance: tests/unit/di_effect_orchestration/test_provider_registry.py::test_provider_manifest_is_assembled_from_registry_descriptor, tests/unit/di_effect_orchestration/test_provider_registry.py::test_platform_adapters_do_not_redeclare_provider_manifest_facts, tests/unit/di_effect_orchestration/test_provider_registry.py::test_provider_export_format_resolution_is_registry_backed, tests/unit/di_effect_orchestration/test_provider_registry.py::test_provider_registry_is_pyproject_optional_dependency_authority

### Requirement: Capability Rail Uses Compiler-Led IR And Evidence As The Reference Path

Capability implementations MUST use compiler-led IR, stable artifacts, and evidence envelopes as the
reference path when moving from authored capability specs to adapter or worker execution.

#### Scenario: capability execution has an inspectable lowering path

- GIVEN a capability author declares a pipeline or future capability spec
- WHEN the capability is compiled for local execution, external projection, or proof
- THEN the compiled output MUST expose a stable intermediate artifact or compiled source
- AND the execution/projection path MUST preserve enough evidence to prove what was run or emitted
- AND vendor-specific output MUST remain downstream from the compiled artifact
- Acceptance: tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_compile_pipeline_attaches_ir, tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_emit_pipeline_ir_builds_envelope, tests/unit/di_effect_orchestration/test_adapter_contracts.py::test_adapters_export_precompiled_source_without_recompile

#### Scenario: data pipeline IR remains the current proof point

- GIVEN a pipeline spec is authored
- WHEN it is compiled into an orchestration source and projected to a provider
- THEN the compiled source's plan MUST carry the IR envelope and CAS hash produced from that spec
- AND the provider export payload MUST carry that same envelope and hash
- AND vendor-specific output MUST remain downstream from that compiled source
- Acceptance: tests/unit/di_effect_data/ir/test_pipeline_ir.py::test_emit_pipeline_ir_binds_one_digest, tests/unit/di_effect_orchestration/test_export_payloads.py::test_build_export_payload_includes_ir_artifacts, tests/unit/di_effect_orchestration/test_adapter_contracts.py::test_adapters_export_precompiled_source_without_recompile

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
- Acceptance: tests/unit/di_effect_orchestration/test_airflow_adapter.py::test_airflow_adapter_export_parity, tests/unit/di_effect_orchestration/test_dagster_adapter.py::test_dagster_adapter_export_parity, tests/unit/di_effect_orchestration/test_prefect_adapter.py::test_prefect_adapter_export_parity, tests/unit/di_effect_orchestration/test_airflow_adapter.py::test_airflow_adapter_projects_the_plan_schedule, tests/unit/di_effect_orchestration/test_dagster_adapter.py::test_build_dagster_definitions_with_stubbed_module, tests/unit/di_effect_orchestration/test_prefect_adapter.py::test_prefect_adapter_deployment_export, tests/unit/di_effect_orchestration/test_dolphinscheduler_adapter.py::test_dolphinscheduler_adapter_definition_export, tests/unit/di_effect_orchestration/test_projection_bundle.py::test_build_projection_bundle_projects_one_precompiled_source_to_many_adapters, tests/unit/di_effect_orchestration/test_export_boundaries.py::test_platform_adapters_do_not_import_pipeline_spec

### Requirement: A Dagster Projection Loads In Dagster

The definitions that the Dagster projection emits SHALL be accepted by the locked Dagster release:
an event sensor MUST name its job exactly once, and the examples' Dagster code location MUST load
with every job, schedule and sensor that its projections declare. The proof MUST load that code
location in Dagster itself, not only through a double of its SDK.

#### Scenario: The code location loads with its sensor

- **WHEN** the examples' Dagster code location is imported with the locked Dagster release installed
- **THEN** it loads without a definition error, and its definitions list the hot path's event
  sensor, the archive's export and reconcile jobs and the daily schedules
- Acceptance: tests/integration/examples/test_dagster_code_location.py::test_the_code_location_loads_with_its_jobs_schedules_and_sensor

#### Scenario: A sensor names its job once

- **WHEN** an event-triggered pipeline is projected into Dagster definitions
- **THEN** its sensor is given the projected job as its one target and no job name beside it
- Acceptance: tests/unit/di_effect_orchestration/test_dagster_adapter.py::test_build_dagster_definitions_projects_event_sensor

### Requirement: Dagster Loads The Examples' Code Location Without An Attribute

The examples' Dagster code location SHALL load through Dagster's own loader when a workspace names
its module without an attribute, and the proof MUST load it that way rather than only checking an
object handed to Dagster.

#### Scenario: Dagster loads the module without an attribute

- **WHEN** Dagster's own validation command loads the examples' Dagster module as a code location
  without naming an attribute
- **THEN** it finds exactly one definitions object in the module and reports the code location as
  valid
- Acceptance: tests/integration/examples/test_dagster_code_location.py::test_dagster_loads_the_module_as_a_code_location_without_an_attribute
