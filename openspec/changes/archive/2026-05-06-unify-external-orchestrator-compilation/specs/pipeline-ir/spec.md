# Delta for pipeline-ir

---

## ADDED Requirements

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

#### Scenario: tool surfaces reuse the canonical adapter projection

- GIVEN a tracked repo tool surface needs an Airflow DAG, Dagster job or definitions object, Prefect
  flow, or DolphinScheduler process-definition payload
- WHEN that tool surface compiles the provider artifact
- THEN it MUST reuse the canonical adapter-owned orchestration plan and projection path
- AND it SHOULD first materialize a `CompiledOrchestrationSource` or projection bundle at the
  tool-entrypoint boundary before provider projection begins
- AND concrete platform adapter `export()` surfaces MUST consume the compiled source rather than
  recompiling raw `PipelineSpec` inputs implicitly
- AND it MUST NOT keep a separate provider-native graph or flow compiler that bypasses the adapter
  contract for the same `PipelineSpec`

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

#### Scenario: provider facts stay single-sourced

- GIVEN Airflow, Dagster, Prefect, or DolphinScheduler provider metadata is needed by adapters,
  optional dependencies, generated requirements, or local tool stacks
- WHEN those surfaces need provider ids, supported versions, image tags, export formats,
  capabilities, or metadata-to-policy bindings
- THEN they MUST read or validate against the canonical orchestration provider registry
- AND platform adapters MUST NOT carry separate manifest capability or export-format facts that
  drift from that registry
- AND optional dependency probes and export-format validation MUST be derived through
  registry-backed provider dependency or projection seams rather than provider-local adapter globals
- AND generated requirements plus local stack runtime versions MUST fail focused drift tests when
  they diverge from the registry

### Requirement: Platform Projections Preserve Native Control-Plane Semantics Without Redefining Kernel Runtime

Platform projections built from the canonical orchestration plan MUST preserve provider-native
control-plane semantics while remaining optional external surfaces rather than durable repo-kernel
runtime owners.

#### Scenario: provider-native projection expresses control-plane semantics only

- GIVEN a canonical orchestration plan is projected into one external orchestrator surface
- WHEN the provider-native artifact is emitted
- THEN Airflow projections MUST express DAG or asset-aware schedule semantics, Dagster projections
  MUST express job, definition, or asset-facing semantics, Prefect projections MUST express flow or
  deployment-facing semantics, and DolphinScheduler projections MUST express workflow-definition or
  API payload semantics
- AND those projections MUST remain optional external control-plane artifacts derived from the
  shared plan
- AND they MUST NOT become the canonical execution contract for repo-kernel durable transitions
