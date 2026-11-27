## ADDED Requirements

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

### Requirement: Runner Results Are Compared Step By Step

The parity harness MUST compare the step-level results of two runner implementations and report
every step that is missing from either side or whose values differ, in step-identifier order. It
MUST report no discrepancy only when both result sets hold the same steps with equal values.

#### Scenario: Golden Pipeline Parity

- GIVEN a validated golden pipeline spec
- WHEN it is executed through both the baseline and the IR-first runner
- THEN the harness MUST report no discrepancy between their step results

#### Scenario: each drift is reported in order

- GIVEN two result sets in which one step differs and another exists on one side only
- WHEN the harness compares them
- THEN it MUST report both steps, each with its reason, in step-identifier order

## MODIFIED Requirements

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

- GIVEN Airflow, Dagster, Prefect, or DolphinScheduler provider metadata is needed by adapters or
  optional dependencies
- WHEN those surfaces need provider ids, supported versions, export formats, capabilities, or
  metadata-to-policy bindings
- THEN they MUST read or validate against the canonical orchestration provider registry
- AND platform adapters MUST NOT carry separate manifest capability or export-format facts that
  drift from that registry
- AND optional dependency probes and export-format validation MUST be derived through
  registry-backed provider dependency or projection seams rather than provider-local adapter globals

### Requirement: Backend Role Membranes Guard Capability And Proof Backends

Backend candidates MUST be admitted through role membranes before they serve proof graphs, CI
parity, durable execution, data ingest, warehouse, metadata, lineage, telemetry, or model tracking.

#### Scenario: role membrane names forbidden ownership

- GIVEN a backend such as a proof graph, workflow engine, data engine, metadata portal, or agent
  platform is proposed
- WHEN the backend is admitted to a pilot or runtime path
- THEN its role membrane MUST state inputs, outputs, allowed ownership, forbidden ownership,
  rollback path, replacement path, and deletion test
- AND semantic truth MUST remain in repository-owned contracts, artifacts, and evidence

#### Scenario: backend pilot measures value before promotion

- GIVEN a backend pilot runs beside the current repo-owned fallback
- WHEN its evidence is reviewed
- THEN promotion MUST depend on correctness parity, latency or maintenance reduction,
  explainability, rollback safety, and user experience
- AND false negatives in proof selection MUST block promotion

## REMOVED Requirements

### Requirement: Execution IR Separates Worker Fabrics From External Orchestrator Exports

**Reason**: The subject is the repository's own governance tooling (the Temporal transition runtime of the kernel), which this Change retires.

**Migration**: None: the behaviour ends; `External Orchestrator Adapters Compile Through One Canonical Plan` keeps the adapter side.

### Requirement: Platform Projections Preserve Native Control-Plane Semantics Without Redefining Kernel Runtime

**Reason**: Product behaviour restated in `pipeline-ir`.

**Migration**: `Platform Projections Express Provider-Native Semantics`.

### Requirement: Capability Lowering Produces Artifacts Before Backend Bindings

**Reason**: The subject is the repository's own governance tooling (transition artifacts of the kernel), which this Change retires.

**Migration**: None: the behaviour ends; `External Orchestrator Adapters Compile Through One Canonical Plan` and `Capability Rail Uses Compiler-Led IR And Evidence As The Reference Path` keep the lowering order.

### Requirement: Proof Selection Optimizes Safe Context And Runtime Cost

**Reason**: Owned by ETHOS: `ethos prove` owns proof selection and execution over its gates.

**Migration**: `ethos plan` and `ethos prove` over the gates declared in `.ethos/profile.toml`.
