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

- GIVEN maintainers need to demonstrate the capability rail in the current Python 3.14 epoch
- WHEN they select a proof path
- THEN the existing pipeline spec to IR/CAS/envelope to compiled orchestration source path MUST be
  treated as the current reference implementation
- AND future IR families MAY be planned only when their current-vs-target gap and proof obligations
  are explicitly recorded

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

### Requirement: A Dagster Projection Loads In Dagster

The definitions that the Dagster projection emits SHALL be accepted by the locked Dagster release:
an event sensor MUST name its job exactly once, and the examples' Dagster code location MUST load
with every job, schedule and sensor that its projections declare. The proof MUST load that code
location in Dagster itself, not only through a double of its SDK.

#### Scenario: The code location loads with its sensor

- **WHEN** the examples' Dagster code location is imported with the locked Dagster release installed
- **THEN** it loads without a definition error, and its definitions list the hot path's event
  sensor, the archive's export and reconcile jobs and the daily schedules

#### Scenario: A sensor names its job once

- **WHEN** an event-triggered pipeline is projected into Dagster definitions
- **THEN** its sensor is given the projected job as its one target and no job name beside it

### Requirement: Dagster Loads The Examples' Code Location Without An Attribute

The examples' Dagster code location SHALL load through Dagster's own loader when a workspace names
its module without an attribute, and the proof MUST load it that way rather than only checking an
object handed to Dagster.

#### Scenario: Dagster loads the module without an attribute

- **WHEN** Dagster's own validation command loads the examples' Dagster module as a code location
  without naming an attribute
- **THEN** it finds exactly one definitions object in the module and reports the code location as
  valid
