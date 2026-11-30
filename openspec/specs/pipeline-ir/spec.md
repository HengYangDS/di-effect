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

#### Scenario: the envelope holds only the keys that the emitter writes

- **GIVEN** a pipeline spec with no SQL step, no `release.version` and no run context
- **WHEN** its IR is emitted
- **THEN** the envelope MUST hold `pipeline.ir.hash`, `policy.profile` and `policy.registry.version`
  and no other key

### Requirement: Substrait-Based Logical Query IR

Relational steps within the Pipeline IR MUST use a subset of the Substrait logical plan
specification.

#### Scenario: Relational Step Translation

- **GIVEN** a SQL-based pipeline step
- **WHEN** translated to Query IR
- **THEN** it MUST represent join/filter/project operations using Substrait-compatible nodes.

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

### Requirement: Capability Rail Uses Compiler-Led IR And Evidence As The Reference Path

Capability implementations MUST use compiler-led IR, stable artifacts, and evidence envelopes as the
reference path when moving from authored capability specs to adapter or worker execution.

#### Scenario: capability execution has an inspectable lowering path

- GIVEN a capability author declares a pipeline or future capability spec
- WHEN the capability is compiled for local execution, external projection, or proof
- THEN the compiled output MUST expose a stable intermediate artifact or compiled source
- AND the execution/projection path MUST preserve enough evidence to prove what was run or emitted
- AND vendor-specific output MUST remain downstream from the compiled artifact

#### Scenario: data pipeline IR remains the current proof point

- GIVEN maintainers need to demonstrate the capability rail in the current Python 3.12 epoch
- WHEN they select a proof path
- THEN the existing pipeline spec to IR/CAS/envelope to compiled orchestration source path MUST be
  treated as the current reference implementation
- AND future IR families MAY be planned only when their current-vs-target gap and proof obligations
  are explicitly recorded

### Requirement: Capability Lowering Produces Artifacts Before Backend Bindings

Capability execution MUST lower declarations into normalized artifacts and IR before binding them to
backend-specific payloads or provider projections.

#### Scenario: backend projection consumes compiled artifacts

- GIVEN a capability declaration such as a pipeline spec or future quant/ML contract
- WHEN it is prepared for execution on an external backend
- THEN the runtime MUST first produce a normalized artifact, IR, plan, or compiled source owned by
  the repository
- AND backend-native payloads MUST be generated from that compiled source rather than becoming the
  semantic source

#### Scenario: compiled orchestration source remains a transition artifact

- GIVEN a `PipelineSpec` has been compiled into a `CompiledOrchestrationSource`
- WHEN adapter-facing orchestration work is normalized for transition runtime planning
- THEN the compiled source MUST be represented as a transition artifact tied to the IR/CAS hash that
  produced it
- AND adapter export surfaces MUST consume the compiled source rather than replacing the transition
  artifact as semantic truth

#### Scenario: adapter projections remain artifact refs

- GIVEN one compiled source has been projected into provider-specific adapter payloads
- WHEN the projection bundle is included in transition runtime planning
- THEN projection names MUST be recorded as projection refs on a transition artifact tied to the
  source IR/CAS hash
- AND provider-native payloads MUST remain replaceable projections rather than durable semantic
  ownership

#### Scenario: evidence links to artifact hashes

- GIVEN a capability run emits proof, lineage, telemetry, quality, or execution evidence
- WHEN the evidence bundle is written
- THEN it MUST link to the normalized artifact or IR hashes that were executed or projected
- AND replay should not require trusting provider-native UI state alone

### Requirement: Backend Role Membranes Guard Capability And Proof Backends

Backend candidates MUST be admitted through role membranes before they serve proof graphs, CI
parity, durable execution, data ingest, warehouse, metadata, lineage, telemetry, or model tracking.

#### Scenario: role membrane names forbidden ownership

- GIVEN a backend such as a proof graph, workflow engine, data engine, metadata portal, or agent
  platform is proposed
- WHEN the backend is admitted to a pilot or runtime path
- THEN its role membrane MUST state inputs, outputs, allowed ownership, forbidden ownership,
  rollback path, replacement path, and deletion test
- AND semantic truth MUST remain in repository-owned contracts, artifacts, evidence, and Chronicle

#### Scenario: backend pilot measures value before promotion

- GIVEN a backend pilot runs beside the current repo-owned fallback
- WHEN its evidence is reviewed
- THEN promotion MUST depend on correctness parity, latency or maintenance reduction,
  explainability, rollback safety, and user experience
- AND false negatives in proof selection MUST block promotion

### Requirement: Proof Selection Optimizes Safe Context And Runtime Cost

Pipeline and transition IR surfaces MUST support changed-scope proof selection that reduces runtime
and token cost while preserving correctness.

#### Scenario: selected proof closure is explainable

- GIVEN a changed set is mapped to subjects and artifacts
- WHEN the proof selector chooses checks or tests
- THEN the selected proof closure MUST include why each proof was selected, why skipped proofs were
  skipped, and which fallback proves the selection
- AND selection evidence MUST be compact enough to include in an agent Proof Card by reference or
  short summary
