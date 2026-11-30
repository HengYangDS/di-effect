# data-platform Specification

## Purpose

Data-platform behaviour of the `di-effect-data`, `di-effect-adapters` and `di-effect-governance` packages:
point-in-time recovery, multi-source fusion, quant profile planning and data-quality checks. Target engines,
provider execution, metadata portals and schedulers stay optional integrations outside this capability.

---

## Requirements

### Requirement: REQ-PIT-001

The platform MUST support point-in-time recovery.

#### Scenario: recover-point-in-time

- **WHEN** a series of CDC events are recorded in the chronicle.
- **THEN** the platform MUST be able to recover the state of any dataset at a specific PIT.
- **AND** the recovered state MUST match the expected state at that timestamp.

### Requirement: Generic Multi-Source Fusion

Multi-source CDC fusion MUST support an arbitrary number of input sources.

#### Scenario: Generic Source Fusion Verification

- GIVEN three distinct row sets (RDBMS, CSV, API)
- WHEN `build_fused_cdc_payload` is called
- THEN the resulting payload MUST include events from all three sources correctly merged by
  timestamp

### Requirement: Data Platform Support Claims Separate Current Reality From Target Design

Data-platform and quant-platform documentation MUST distinguish current implementation reality,
active program sequencing, selected target design, and archive-only evidence before claiming support
for tools, runtimes, package topology, or platform centers.

#### Scenario: selected target centers are not current support claims

- GIVEN a target design selects SeaTunnel, Pants, Dagger, Python `>=3.12`, or another future platform
  center
- WHEN current-epoch docs, CLI output, or implementation plans describe repository support
- THEN the claim MUST state whether the center is current-active, program-active, target-design, or
  absent
- AND target-design selections MUST NOT be presented as implemented support until tracked code, tool
  surfaces, and proof lanes exist

#### Scenario: OpenMetadata is current support with its proof

- GIVEN the governance package registers tables in OpenMetadata and a service test creates a table,
  sends a lineage event and reads both back from a real OpenMetadata server
- WHEN docs or implementation plans describe OpenMetadata
- THEN they MAY present it as current support for the data map and as a lineage receiver
- AND they MUST name the server release that the service test runs

#### Scenario: gap registers bind target ambition to current code evidence

- GIVEN a data-platform target is stronger than current implementation reality
- WHEN maintainers plan a landing slice
- THEN the plan MUST name the current code surface that will be extended
- AND it MUST name the missing proof or runtime surface that keeps the target from being current
  support
- AND it MUST preserve the current Python 3.12 epoch constraint until a gate changes it

#### Scenario: quant platform target material remains deferred evidence

- GIVEN archived extraction, blueprint, or target-topology material names P312, SeaTunnel, Pants,
  Dagger, or other target data-platform roles
- WHEN current Python 3.12 support is described
- THEN those references MUST remain target evidence or proof obligations
- AND current data-platform guides or runtime commands MUST NOT present those roles as active LTS
  support

#### Scenario: post-LTS backend activation remains machine-readable but deferred

- GIVEN readiness or execution capsules mention target backend activation
- WHEN current-LTS support is described
- THEN post-LTS backend activation MUST be represented as a deferred boundary with prerequisites and
  topology or proof refs
- AND the payload MUST NOT claim current support for provider execution, target data engines, target
  schedulers, metadata portals, lineage systems, or model registries

#### Scenario: historical target evidence does not feed epoch readiness

- GIVEN archived extraction evidence contains deferred P312, Rust, data-platform, provider, or
  target-backend material
- WHEN Python 3.12 epoch readiness is emitted
- THEN the readiness payload MUST depend on runtime floor, upper-bound, and compatibility-boundary
  facts rather than extraction corpus packs
- AND it MUST NOT claim current provider execution, target data-engine execution, or active
  data-platform backend support until a governed owner task implements and proves those adapters

### Requirement: Quant Platform Capability Lowers Through Repo-Owned Semantics First

The quant platform capability rail MUST lower through repo-owned contracts, IR, pipeline specs,
compiled sources, and evidence before projecting into external tools, portals, schedulers, or
warehouse runtimes.

#### Scenario: vendor runtimes stay downstream

- GIVEN a quant data workflow is authored for ingestion, PIT, quality, lineage, metadata, serving,
  or publication
- WHEN the workflow is compiled or projected
- THEN repo-owned semantic artifacts MUST define the meaning before any vendor runtime or portal is
  treated as an owner
- AND external schedulers, metadata portals, warehouses, lineage tools, and dashboards MUST remain
  adapters, projections, execution shells, or evidence sinks

#### Scenario: current data/orchestration path is the first capability reference implementation

- GIVEN a new capability-pack design needs a concrete implementation pattern
- WHEN maintainers choose the first reference path
- THEN the existing `PipelineSpec`, pipeline/query IR, CAS envelope, compiled orchestration source,
  and adapter contract SHOULD be used before inventing a generic capability framework
- AND new capability abstractions MUST NOT bypass the existing data/orchestration gold path without
  a documented code and docs rationale

#### Scenario: quant platform support is capability-pack support before vendor-platform support

- GIVEN a quant platform scenario needs ingestion, PIT construction, quality checks, lineage,
  serving, publication, or audit
- WHEN current-epoch support is described or implemented
- THEN the support claim MUST name the repo-owned capability pack, spec, IR, compiled source, proof,
  and evidence path first
- AND external engines, portals, schedulers, warehouses, and metadata systems MUST remain downstream
  projections until tracked adapters and proof lanes make them current-active support

### Requirement: Quant And ML Capability Uses The Shared Transition Kernel

Quant and ML platform capabilities MUST be represented as governed subjects, contracts, transitions,
evidence, and Chronicle facts over the shared transition kernel.

#### Scenario: capability object is a governed subject

- GIVEN a data source, dataset, feature, label, training run, model, backtest, signal, risk rule,
  portfolio rule, or service boundary is authored
- WHEN it enters the capability rail
- THEN it MUST have a contract or subject card, proof seed, artifact or IR representation, evidence
  path, and Chronicle-ready fact boundary
- AND no data engine, notebook, model registry, serving backend, or metadata portal may own the
  semantic truth alone

#### Scenario: current support claims stay separate from target design

- GIVEN target design identifies a selected quant/ML backend or data carrier
- WHEN active docs, specs, CLI, or tests describe current support
- THEN they MUST distinguish current implemented support, pilot target, target design, and
  archive-only history
- AND unimplemented target backends MUST NOT be described as active LTS runtime support

### Requirement: Capability Pack Starts From Current Pipeline Lowering Path

The first LTS capability pack MUST build on the existing pipeline specification, IR emission, CAS
envelope, plan compilation, orchestration source compilation, and adapter projection path.

#### Scenario: capability pack metadata overlays remain object-valued

- GIVEN a current-LTS capability pack contract merges manifest metadata with caller metadata
- WHEN metadata overlays contain non-string values
- THEN the contract MUST preserve object-valued metadata rather than narrowing overlays to
  string-only payloads
- AND strict validation gates MUST be able to type-check the merge without changing provider,
  mutation, evidence, or target-backend execution support

#### Scenario: capability pack compiles through existing data and orchestration semantics

- GIVEN a user authors a pipeline capability spec
- WHEN the LTS capability pack compiles it
- THEN compilation MUST reuse deterministic `PipelineSpec` graph projection, pipeline or query IR,
  CAS envelope emission, `PipelinePlan`, and `CompiledOrchestrationSource` where applicable
- AND provider-specific runtime payloads MUST remain downstream projections or adapter bindings

#### Scenario: orchestration compilation lowers before adapter projection

- GIVEN a pipeline capability spec has been compiled into a `CompiledOrchestrationSource`
- WHEN the capability pack prepares it for runtime planning
- THEN the compiled source MUST lower into a transition plan with repository-owned subject refs,
  contract ids, owner surfaces, artifact hashes, proof ids, profile context, and pack metadata
- AND Airflow, Dagster, Prefect, DolphinScheduler, or other provider payloads MUST remain adapter
  projections after that compiled-source transition boundary

#### Scenario: adapter projection bundle lowers before provider execution

- GIVEN a compiled orchestration source has been projected into one or more adapter payloads
- WHEN the projection bundle is normalized for runtime planning
- THEN it MUST lower into a transition plan with projection subject refs, projection contract ids,
  owner surfaces, artifact hashes, projection refs, proof ids, profile context, and pack metadata
- AND provider scheduler execution MUST remain out of scope until a later runtime adapter, evidence
  sink, and rollback proof are implemented

#### Scenario: capability packs carry evidence sink refs

- GIVEN a data pipeline, compiled orchestration source, or orchestration projection capability pack
  is normalized for transition runtime planning
- WHEN the pack manifest declares evidence sink refs
- THEN the resolved runtime plan metadata MUST preserve those refs as pack evidence-sink context
- AND those refs MUST NOT imply provider execution, proof execution, or evidence writing unless a
  runtime adapter is explicitly invoked

#### Scenario: capability pack manifest describes current LTS support

- GIVEN the current data pipeline capability pack is exposed through runtime planning
- WHEN a profile or pack manifest is applied
- THEN the manifest MUST describe the capability rail, pipeline subject kind, pipeline IR contract,
  current owner surfaces, entrypoint refs, default mode, proof ids, and metadata
- AND it MUST NOT claim quant/ML engine, orchestration adapter, lineage portal, or model registry
  support that has not been implemented and proven on the LTS line

#### Scenario: capability authoring contract exposes lifecycle refs

- GIVEN a current LTS capability pack is projected through catalog, readiness, template, or profile
  check surfaces
- WHEN the capability contract is emitted
- THEN it MUST include subject kinds, required and optional profile fields, supported modes, effect
  levels, proof ids, evidence sink refs, authoring stages, composition refs, validation refs, and
  runtime-plan lowering refs
- AND those refs MUST remain compact projection data rather than executing providers, proofs, or
  target backends

#### Scenario: capability contracts expose runtime-plan registries

- GIVEN a current-LTS capability pack contract is projected
- WHEN the contract is emitted through catalog, readiness, template, or profile-check surfaces
- THEN it MUST include a runtime-plan registry with boundary, lowering refs, subject kinds, contract
  ids, proof ids, evidence sink refs, and current-LTS closure
- AND the registry MUST state that provider execution and target backend execution are not current
  support

#### Scenario: capability contracts expose composition graph refs

- GIVEN a current-LTS capability pack contract is projected
- WHEN the contract is emitted
- THEN it MUST include a compact composition graph over capability pack, transition profile, runtime
  plan, proof set, evidence sink, and downstream boundary nodes
- AND the graph MUST expose composition refs, validation refs, runtime-plan lowering refs, and
  downstream boundaries without executing providers or target backends

#### Scenario: quant profile proves authoring output without target backend execution

- GIVEN the tracked quant data-platform profile template selects the current data pipeline pack
- WHEN the profile is checked or planned
- THEN the output MUST include the selected capability contract id and runtime-plan lowering refs
- AND it MUST keep target engines, schedulers, metadata portals, lineage systems, and model
  registries outside current-LTS execution support

#### Scenario: quant profile local apply writes evidence without target backend execution

- GIVEN the tracked quant data-platform profile template selects the current data pipeline pack
- WHEN the profile is run through explicit local filesystem apply closure
- THEN the run MUST produce workcell and evidence refs
- AND proof execution MUST be limited to declared local proof commands
- AND provider execution, mutation, and target engine execution MUST remain unsupported

#### Scenario: quant contracts extend rather than bypass pipeline lowering

- GIVEN quant/ML contracts need dataset, feature, label, model, backtest, signal, or service
  semantics
- WHEN they are introduced on the LTS line
- THEN they SHOULD extend the current pipeline, metadata, IR, and orchestration lowering path where
  the fit is natural
- AND they MUST record a new owner and proof closure before bypassing that path

### Requirement: Capability Evidence Is Promotion Boundary

Capability results MUST not become durable product truth until replayable evidence is attached and
accepted.

#### Scenario: model or signal promotion requires evidence

- GIVEN a model, strategy, signal, portfolio, risk, or service output is proposed for promotion
- WHEN the promotion transition is evaluated
- THEN the transition MUST attach data snapshot refs, feature or label refs where applicable,
  reproducibility command, metrics, validation or backtest evidence, rollback path, and Chronicle
  refs
- AND notebook output, dashboard status, or provider registry state alone MUST be treated as
  projection evidence rather than final truth

### Requirement: External Quant Fixture Demonstrates Current Observe/Advise Support

The data-platform examples MUST include a tracked external project profile fixture under the
canonical examples topology that proves the current LTS observe/advise governance boundary over a
quant-like subject without claiming target backend support.

#### Scenario: tracked external profile runs through Gate A

- GIVEN the tracked external runtime profile fixture under
  `examples/data_platform/governance/external_runtime_profile/`
- WHEN the fixture is copied into a temporary external project and run with
  `di-effect repo governance external-run --filesystem-runtime`
- THEN the runtime MUST produce a successful Gate A payload
- AND the payload MUST identify the quant-like subject ids
- AND the payload MUST include filesystem evidence refs
- AND mutation MUST remain unsupported and not executed

#### Scenario: target data-platform design stays behind its activation gate

- GIVEN archived extraction, blueprint, topology, or spec material names P312, SeaTunnel,
  OpenMetadata, Pants, Dagger, or other target backend roles
- WHEN current LTS examples, specs, or runtime output describe support
- THEN they MUST treat that material as target design or proof obligation unless tracked adapters
  and validation make it current support
- AND the current fixture MUST prove only profile-driven observe/advise governance over local files
  and explicit proof commands

### Requirement: Capability Pack LTS Reference Surface Is Discoverable

Current data-platform capability-pack support MUST be discoverable through the shared transition
pack catalog before target backend or provider-platform claims are treated as current support.

#### Scenario: data and orchestration packs appear as capability packs

- GIVEN the current LTS data pipeline, compiled orchestration, and orchestration projection pack
  builders exist
- WHEN the transition pack catalog is filtered to the capability rail
- THEN it MUST include the current data pipeline capability pack
- AND it MUST include compiled orchestration and orchestration projection capability packs
- AND those entries MUST identify repo-owned contracts, owner surfaces, and entrypoint refs before
  any external provider runtime is treated as an owner

#### Scenario: target backends stay outside current pack discovery

- GIVEN archived extraction, blueprint, topology, or spec material names future target roles such as
  P312, Pants, Dagger, SeaTunnel, OpenMetadata, DolphinDB, or other backend centers
- WHEN current LTS transition packs are listed
- THEN those target roles MUST NOT appear as current-active pack support unless tracked code and
  proof lanes implement them on the current line

#### Scenario: capability readiness keeps target engines behind the gate

- GIVEN current data-pipeline, compiled-orchestration, and orchestration-projection pack manifests
  are available
- WHEN `di-effect repo transition readiness --rail capability` is invoked
- THEN the readiness payload MUST classify those repo-owned packs as current LTS capability support
- AND it MUST classify target engines, target platform centers, provider execution, and provider
  persistence as not current support unless tracked code and proof lanes implement them
- AND quant/data-platform scenarios MUST remain capability-pack support claims before vendor or
  target-backend execution claims

#### Scenario: capability pack entries expose authoring contracts

- GIVEN the current LTS data pipeline, compiled orchestration, and orchestration projection pack
  builders exist
- WHEN capability packs are projected through catalog or readiness JSON
- THEN each capability pack MUST expose a capability-pack contract id
- AND the contract MUST name required profile fields, optional profile fields, supported modes,
  effect levels, repo-owned owner surfaces, entrypoint refs, proof ids, and evidence sink refs
- AND the contract MUST identify provider-neutral transition planning and local filesystem
  state/advice/proof/evidence closure as the current LTS runtime boundary

#### Scenario: capability profiles receive bounded local observe/advise evidence

- GIVEN a current LTS capability profile selects the data-pipeline, compiled-orchestration, or
  orchestration-projection pack
- WHEN it runs through `--effect-level advise --filesystem-runtime`
- THEN the produced workcell MUST include local state and advice refs alongside local evidence,
  Chronicle, projection, and optional proof refs
- AND the profile MUST still classify provider execution, provider persistence, mutation, rollback,
  block mode, auto mode, and target data engines as downstream or unsupported current-LTS behavior

#### Scenario: capability profiles receive bounded local apply evidence

- GIVEN a current LTS capability profile selects the data-pipeline, compiled-orchestration, or
  orchestration-projection pack
- WHEN it runs through `--effect-level apply --filesystem-runtime`
- THEN the produced workcell MUST include local state and advice refs alongside proof, evidence,
  Chronicle, and projection refs
- AND the profile MUST still classify provider execution, provider persistence, mutation, rollback,
  block mode, auto mode, and target data engines as downstream or unsupported current-LTS behavior

#### Scenario: current contracts keep target systems downstream

- GIVEN a capability pack contract is emitted for current LTS support
- WHEN a caller inspects downstream boundaries
- THEN provider execution, provider persistence, target data engines, target schedulers, metadata
  portals, lineage systems, and model registries MUST remain downstream boundaries
- AND the contract MUST NOT claim those downstream systems as current support without tracked
  adapters and proof lanes

#### Scenario: profile checks follow capability contract required fields

- GIVEN a shared transition profile selects a current capability pack
- WHEN the profile is explained or checked
- THEN diagnostics MUST use the selected capability pack contract's required profile fields as the
  readiness boundary
- AND optional contract fields such as root refs, proof ids, command refs, and evidence sink refs
  MUST NOT create warning status by themselves
- AND missing contract-required fields MUST still produce warning status

#### Scenario: examples docs describe current LTS support through repo-owned packs

- GIVEN a maintainer opens the data-platform examples docs
- WHEN those docs describe current data-platform support
- THEN the docs MUST route support lookup through `di-effect repo transition packs`,
  `di-effect repo transition readiness --rail capability`, the data-platform golden-path workflow,
  and current transition profile commands
- AND the docs MUST describe the repo-owned lowering path from `PipelineSpec` through IR/CAS,
  `PipelinePlan`, `CompiledOrchestrationSource`, projection bundles, transition plans or profiles,
  and local evidence refs
- AND provider execution, provider persistence, mutation, rollback, target data engines, target
  schedulers, metadata portals, lineage systems, and model registries MUST remain downstream or
  target-design boundaries unless separately implemented and proven

#### Scenario: orchestration-facing example docs name compile-before-projection boundary

- GIVEN quant, hot-path, or orchestration example docs mention provider adapter projections
- WHEN they describe how those projections are built
- THEN they MUST state that orchestrator-facing sources are compiled with
  `compile_orchestration_source(...)` before adapter or projection-bundle generation
- AND they MUST state that projection bundles prove payload shape without executing provider
  schedulers or persisting provider state

#### Scenario: example code exposes semantic subjects instead of stage or PoC posture

- GIVEN an example runner, builder, payload, or data-platform smoke test exposes a public example
  subject
- WHEN that subject is part of the current examples surface
- THEN it MUST use semantic names such as pipeline monitoring, catalog governance, micro-batch
  streaming, compliance guardrails, feature-store reference, or local reference payloads
- AND it MUST NOT expose `stage1` through `stage5`, `PoC`, or generic platform ownership as the
  public example contract
- AND provider portal emission MUST remain outside example-runner behavior unless separately proven
  as a current support surface

### Requirement: Quant Data-Platform Profile Preset Stays On Current LTS Semantics

The profile template surface MUST offer a quant data-platform scenario that lowers through the
current data-pipeline capability pack without claiming unimplemented target backends.

#### Scenario: quant scenario selects the data-pipeline pack

- GIVEN an operator asks for
  `di-effect repo transition profile-template --scenario quant-data-platform`
- WHEN the profile template is rendered
- THEN it MUST select the `data-pipeline` capability pack
- AND it MUST seed a quant-like pipeline subject, proof id, and evidence sink
- AND the metadata MUST state that target backends remain downstream rather than current support

#### Scenario: generated capability profiles carry contract metadata

- GIVEN an operator renders a shared transition profile for a current capability pack
- WHEN the generated profile metadata is inspected
- THEN it MUST include the selected capability contract id
- AND it MUST include the runtime-plan boundary, required profile fields, optional profile fields,
  current LTS closure, and downstream boundaries
- AND this metadata MUST NOT imply provider execution, provider persistence, mutation, or target
  backend support

### Requirement: Quant Data-Platform Profile Proves Current Runtime Plans

The quant data-platform profile presets MUST bind current LTS support to repository-owned data and
orchestration runtime-plan proof commands and MUST label downstream data engines as outside the
local filesystem closure.

#### Scenario: quant apply runs data and orchestration proof commands

- GIVEN an operator renders
  `di-effect repo transition profile-template --scenario quant-data-platform`
- WHEN the resulting profile is run with
  `di-effect repo transition run --effect-level apply --filesystem-runtime`
- THEN the declared proof command MUST target current data pipeline and orchestration runtime-plan
  tests
- AND successful execution MUST write local evidence, Chronicle-ready event, and projection JSON
- AND the profile metadata MUST state that downstream target data engines are not executed by this
  closure

#### Scenario: quant preset remains a capability profile

- GIVEN the quant data-platform scenario is rendered
- WHEN its profile payload is inspected
- THEN it MUST select the `capability` rail and `data-pipeline` pack
- AND it MUST seed a quant-like pipeline subject, proof ids, and an evidence sink
- AND it MUST NOT claim current execution support for target schedulers, portals, warehouses,
  lineage systems, or model registries

#### Scenario: quant research workcell closes local evidence only

- GIVEN an operator renders the quant research workcell profile preset
- WHEN the profile is run through explicit local filesystem apply closure
- THEN the selected subjects MUST cover dataset, feature-set, and backtest workcell refs
- AND the run MUST produce local workcell and evidence refs through declared proof commands
- AND provider execution, mutation, and target engine execution MUST remain unsupported in current
  LTS

#### Scenario: quant observe-advise emits advice refs without target backend execution

- GIVEN the quant data-platform profile selects the current data-pipeline capability pack
- WHEN it runs through explicit local filesystem advise closure
- THEN the run MUST produce bounded workcell advice refs and an advice card
- AND provider execution, mutation, and target data-engine execution MUST remain unsupported
  current-LTS behavior

### Requirement: Quant Capability Profiles Stay Current-LTS And Target-Aware

The data-platform capability rail MUST provide profile presets for current quant examples while
clearly separating current local proof/evidence support from P312 target-engine support.

#### Scenario: quant scenario presets compile into capability transition profiles

- GIVEN an operator selects a supported quant capability scenario
- WHEN the transition profile template command renders the profile
- THEN the profile MUST select the capability rail, the current data-pipeline pack, scenario subject
  refs, proof ids, command refs, evidence sink refs, and observe/advise interventions
- AND its metadata MUST identify current support as profile-driven planning plus local
  proof/evidence closure

#### Scenario: target platform metadata is not an execution claim

- GIVEN a quant scenario includes target-domain metadata
- WHEN the profile is rendered
- THEN target-domain metadata MUST remain descriptive
- AND provider or target engine execution MUST remain downstream of current-LTS transition planning

#### Scenario: quant scenarios expose agentic capsule metadata

- GIVEN an operator renders a quant transition profile scenario
- WHEN the generated profile is inspected by an agent
- THEN metadata MUST expose the capability domain, data temporality when known, current adapter
  gate, and agentic context surface
- AND the metadata MUST not claim target data-engine execution in current LTS

### Requirement: Capability Packs Project As Governed Subjects

Current-LTS data-platform and quant capability-pack support MUST project as governed subjects with
coordinates, owner refs, proof refs, and local evidence boundaries before any target backend support
claim.

#### Scenario: capability packs keep current-LTS coordinates

- GIVEN the execution capsule reports Tao convergence posture
- WHEN it includes the capability-pack-generalization subject closure
- THEN the closure MUST classify the row as a capability rail subject with current-LTS lifecycle and
  proof/evidence state
- AND target backend execution MUST remain outside current support unless tracked adapters and proof
  lanes implement it

#### Scenario: quant/data platform remains local evidence support

- GIVEN a quant or data-platform profile is summarized through capability pack refs
- WHEN the profile is current-LTS
- THEN the evidence posture MUST remain local observe, advise, or apply closure
- AND downstream provider, scheduler, or data engine execution MUST remain deferred target design

### Requirement: DolphinDB Primary System Of Record

The data platform MUST treat DolphinDB as the only primary warehouse and the only primary system of
record on the selected quant-platform target path.

#### Scenario: dolphindb is primary sor

- GIVEN a platform workload lands into the selected quant data architecture
- WHEN the workload needs canonical ODS, PIT, DWD, DWS, or serving-state storage
- THEN the canonical state MUST live in DolphinDB
- AND object storage or file storage MUST remain archive, replay, or interchange surfaces only

### Requirement: SeaTunnel Primary Ingest Plane

The data platform MUST use SeaTunnel as the primary ingest and CDC system, with Zeta as the default
engine, Flink as the bounded fallback engine, and Debezium bounded to compatibility ingress only.

#### Scenario: seatunnel is primary ingest plane

- GIVEN a source requires snapshot or CDC ingestion
- WHEN the platform defines the governed mainline runtime for that ingest path
- THEN it MUST compile or project to SeaTunnel with an explicit engine profile
- AND the default engine profile MUST be `zeta` for new platform work
- AND the `flink` profile MAY be used only when an existing Flink estate, advanced stream/state
  processing requirement, or a validated Zeta connector or feature gap justifies it
- AND Debezium MAY appear only as a bounded compatibility ingress rather than a parallel primary
  runtime

### Requirement: External Compute Roles

The data platform MUST assign non-overlapping roles to Arrow, Polars, Ray, and Dask.

#### Scenario: arrow polars ray dask roles are not peers

- GIVEN maintainers define external compute or interchange boundaries
- WHEN they choose among Arrow, Polars, Ray, and Dask
- THEN Arrow MUST act as the interchange ABI
- AND Polars MUST act as the local external compute engine
- AND Ray MUST act as the optional distributed external Python compute plane
- AND Dask MUST remain compatibility-only rather than a new first-party center

### Requirement: Quant Target Topology Boundary Reports Contract-Only Support

The quant data-platform target topology MUST expose selected target roles, role membranes, deletion
tests, proof obligations, and unsupported execution claims as structured target evidence.

#### Scenario: target topology record preserves role membranes and deletion tests

- GIVEN the selected quant target architecture is read
- WHEN the post-LTS topology boundary payload is built
- THEN the payload MUST include the target architecture `support_claim`
- AND it MUST include role membrane ids and deletion-test coverage
- AND it MUST include evidence refs to the data-platform target architecture and relevant specs

#### Scenario: target contract is not target backend execution

- GIVEN the quant target topology boundary payload exists
- WHEN agents or tests inspect runtime claims
- THEN provider execution, provider persistence, network IO, Rust hot-path runtime, and target
  backend execution MUST remain unsupported
- AND target backend activation MUST require separate adapter implementation and proof evidence

### Requirement: Data Platform Keeps Frameworks Behind Owned Contracts

The data platform MUST keep external framework integrations behind repo-owned contracts, registries,
and optional dependency boundaries until a concrete adapter contract promotes a framework into
production semantics. Terminal contract scanners that read active documentation to police
target-design support claims MUST use canonical repository text IO helpers instead of direct file
reads.

#### Scenario: data-quality engines remain optional probes

- GIVEN active data-platform docs mention Great Expectations, Soda, or Pandera
- WHEN those docs describe validation, quality evidence, or platform service ownership
- THEN they MUST describe those engines as optional probes or compatibility lanes unless a concrete
  adapter contract promotes one
- AND repo-owned quality IR, registries, and contracts MUST remain the semantic owner for data
  quality meaning

#### Scenario: terminal data frameworks remain target-design until promoted

- GIVEN terminal architecture records mention SeaTunnel, DolphinDB, Arrow, Parquet, Zarr, or Rust
  hot-path roles
- WHEN active docs or architecture projections describe support status for those roles
- THEN the role MUST remain `target-design` unless tracked promotion evidence refs exist
- AND active docs MUST NOT describe those roles as current support without a target-design,
  unsupported, deferred, or not-current qualifier
- AND data-platform target topology remains the owner for SeaTunnel and DolphinDB target details

#### Scenario: terminal overclaim scanner uses canonical text line reads

- GIVEN the terminal framework overclaim scanner evaluates active repository documentation
- WHEN it reads documentation lines to report target-design overclaims with line numbers
- THEN it MUST read those lines through the canonical stdlib text IO helper
- AND it MUST NOT read the file directly through `Path.read_text(...).splitlines()`

### Requirement: Native Hot-Path Proof Pack Preserves Carrier Role Split

The data platform MUST represent native hot-path target proof as repo-owned contract records that
separate hot matrix publication semantics from carrier-specific runtime mechanisms.

#### Scenario: proof pack records representative alpha-consumer evidence

- GIVEN BP-034 native hot-path evidence is promoted into a terminal proof pack
- WHEN the proof pack is projected through the terminal architecture contract
- THEN it MUST include representative alpha-reader shapes, reader counts, target consumer count,
  local PoC refs, benchmark observations, carrier decisions, and a publication contract
- AND the benchmark observations MUST be treated as local relative role evidence rather than a
  production SLA claim
- AND the proof pack MUST NOT copy benchmark logs, row samples, array chunks, generated provider
  payloads, or provider session state into tracked source

#### Scenario: carrier roles remain non-overlapping

- GIVEN a native hot-path proof pack records carrier decisions
- WHEN memmap, `.npy open_memmap`, Rust mmap/shared memory, safetensors, Arrow IPC mmap, Zarr v3,
  Icechunk, and Parquet/Iceberg appear in the proof pack
- THEN raw memmap and `.npy open_memmap` MUST remain same-host dense ndarray projection carriers
- AND Rust mmap/shared memory MUST remain a future native handler rail behind parity and benchmark
  proof
- AND safetensors MUST remain an immutable self-contained tensor snapshot carrier
- AND Arrow IPC mmap or Feather MUST remain a tabular columnar handoff carrier
- AND Zarr v3 MUST remain a durable governed chunked N-D array carrier rather than a strict
  `numpy.memmap` replacement
- AND Icechunk and Parquet/Iceberg MUST remain versioned object-store array or durable tabular exit
  carriers rather than hot mutable ndarray authorities

#### Scenario: proof pack does not activate target runtimes

- GIVEN the native hot-path proof pack is valid
- WHEN agents or tests inspect current support claims
- THEN provider execution, target backend execution, Rust hot-path runtime support, Zarr as strict
  memmap replacement, Arrow or safetensors as mutable ndarray authority, and benchmark-as-SLA claims
  MUST remain false
- AND runtime activation MUST require a separate adapter or native implementation slice with
  evidence, rollback, and carrier replacement proof

#### Scenario: proof pack contract tests keep typed helper boundaries

- GIVEN native hot-path proof-pack contract tests build representative proof-pack and
  carrier-decision records
- WHEN strict quality gates inspect those helpers
- THEN helper return types MUST name the canonical proof-pack and carrier-decision record types
- AND the tests MUST NOT rely on untyped helper return boundaries to exercise proof-pack validation

### Requirement: Capability Target Support Uses Contract And Hot Publication Boundaries

Data-platform target support MUST lower quant data, lakehouse-style publication, hybrid cloud, ML,
DL, backtest, trading, batch production, stream production, and native hot paths through repo-owned
contracts, IR, effect programs, event emission, evidence, and Chronicle boundaries before any
external engine, carrier, registry, scheduler, broker, or cloud runtime is treated as selected
support.

#### Scenario: target scenario support stays contract-first

- GIVEN a capability plan names quant data, lakehouse, hybrid cloud, ML, DL, backtest, trading,
  batch, stream, or native hot-path support
- WHEN docs, specs, command output, or implementation plans describe that support
- THEN the claim MUST name the repo-owned contract or IR owner before naming SeaTunnel, DolphinDB,
  Arrow, Parquet, Iceberg, Zarr, Icechunk, Ibis, DataFusion, Polars, DuckDB, MLflow, Feast, broker
  gateways, or Rust handlers
- AND target-design mechanisms MUST remain non-current until a governed implementation slice lands
  code, proof, evidence, rollback, and local closeout

#### Scenario: query frameworks remain one IR band

- GIVEN a relational data slice evaluates Ibis, SQLGlot, Substrait, DuckDB, DataFusion, Polars, or
  DolphinDB SQL or scripts
- WHEN the slice defines repository IR authority
- THEN those tools MUST remain under `QueryIR` or `ExecutionIR` as authoring front ends, exchange
  artifacts, execution handlers, or parity proof tools
- AND they MUST NOT own dataset identity, PIT semantics, feature identity, policy truth, evidence
  judgment, native hot-path publication, or Chronicle facts

#### Scenario: hot matrix publication replaces naked memmap

- GIVEN same-host dense alpha, feature, or simulation matrices are refreshed for many local readers
- WHEN memmap, `.npy open_memmap`, Rust mmap or shared memory, safetensors, Arrow IPC mmap, Zarr,
  Icechunk, or Parquet/Iceberg carriers are selected
- THEN the selection MUST be represented as `NativeHotPathIR` plus `HotMatrixPublication`
- AND the publication MUST include subject id, contract hash, shape, dtype, order, dimensions, epoch
  id, freshness policy, writer id, atomic publish or fence strategy, reader compatibility, proof
  command, benchmark command, fallback carrier, cold exit substrate, evidence refs, and a
  Chronicle-ready fact boundary
- AND raw memmap or `.npy open_memmap` MAY remain the first hot carrier only as governed same-host
  dense ndarray projection rather than semantic truth
- AND Zarr MUST remain a durable governed chunked N-D artifact mechanism rather than a strict
  `numpy.memmap` replacement

#### Scenario: carrier roles stay boundary-specific

- GIVEN a capability slice publishes data or tensors for local research, hot alpha consumption,
  ML/DL training, backtest replay, service handoff, or hybrid-cloud exit
- WHEN maintainers select a carrier
- THEN Arrow IPC mmap or Feather MUST be used only as tabular columnar handoff or proof carrier
- AND Parquet MUST remain durable tabular archive and cold exit
- AND Iceberg MUST require a separate activation gate for multi-engine lakehouse table semantics
- AND safetensors MUST remain immutable tensor snapshot or bundle carrier
- AND Zarr v3 and Icechunk MUST remain governed chunked array, tensor, or object-store evolution
  carriers
- AND no carrier metadata alone may own PIT, quality, feature, model, backtest, risk, or promotion
  semantics

#### Scenario: rust hot path is a provider rail

- GIVEN profiling identifies a Python data, matrix, backtest, risk, or service hot path
- WHEN Rust, PyO3, maturin, arrow-rs, DataFusion, mmap crates, shared-memory crates, or native
  kernels are proposed
- THEN the implementation MUST sit behind `NativeHotPathIR` or a named execution handler membrane
- AND it MUST prove parity, performance value, Python boundary behavior, build or wheel closure,
  fallback behavior, and rollback before current support is claimed
- AND Rust MUST NOT replace `di-effect-core` semantics, contracts, effect programs, evidence, or
  Chronicle ownership

#### Scenario: PoC evidence does not activate production support

- GIVEN local PoC summaries, archived extraction material, or external-package observations are used
  to justify a data-platform target role
- WHEN a change promotes or references that evidence
- THEN it MUST state the workload shape, current environment availability, measured or observed
  boundary, unsupported claims, and deletion target
- AND the evidence MUST remain relative role evidence until a governed adapter or runtime slice
  lands implementation proof, rollback proof, and local closeout

### Requirement: Data Platform Mechanism Roles Are Machine-Readable

Quant data, query, lakehouse, carrier, hot-path, ML/DL, backtest, and trading mechanism roles MUST
be represented as machine-readable records before they are used as selected target architecture
evidence. The records MUST keep repo-owned contracts, IR, evidence, and Chronicle facts above
framework mechanisms.

#### Scenario: modern data mechanisms remain bounded roles

- GIVEN terminal architecture names Ibis, SQLGlot, Substrait, DuckDB, DataFusion, Polars, Arrow,
  PyArrow, Parquet, Iceberg, Delta, Zarr, Icechunk, Lance, numpy memmap, safetensors, Rust, Feast,
  MLflow, W&B, PyTorch, Ray, vectorbt, backtrader, or broker adapters
- WHEN those mechanisms are projected into terminal architecture or an agent capsule
- THEN each mechanism MUST appear in a data-platform role record with semantic authority refs,
  support stage, IR refs, authority refs, allowed outputs, forbidden ownership, proof gates,
  rejected simplifications, fallback, warm alternate, cold exit, agent-budget note, and performance
  note
- AND no mechanism role MAY claim semantic-owner, truth-owner, or source-of-truth authority
- AND target, PoC, deferred, and resolver-lane rows MUST NOT imply current backend activation

### Requirement: Hot Matrix Publication Evidence Is Machine-Readable

Same-host dense alpha, feature, or simulation matrix publication MUST record consumer observations
and carrier candidate evaluations under `NativeHotPathIR` and `HotMatrixPublication` before any
carrier is described as replacing ad hoc `numpy.memmap`.

#### Scenario: consumer observations bind external source evidence

- GIVEN source inspection finds same-host matrix consumers in a private repository
- WHEN the terminal native hot-path proof pack is projected
- THEN the publication contract MUST include consumer-observation records with source ref, observed
  access pattern, consumer boundary, metadata authority, refresh boundary, carrier refs, required
  publication fields, and conclusion
- AND those records MUST identify where shape, dtype, dimensions, universe or calendar version,
  epoch, writer, fence, atomic publish, reader compatibility, freshness, stale-read policy, hash,
  and evidence fields must move out of consumer-side assumptions

#### Scenario: local micro-PoC remains bounded evidence

- GIVEN a local micro-PoC exercises raw `numpy.memmap`, `np.load(..., mmap_mode="r")`, checksum
  parity, and atomic manifest replacement
- WHEN that evidence is referenced by the terminal hot-path proof pack
- THEN the proof pack MUST retain only a bounded `local-poc:` reference and summarized observation
  ids in tracked source
- AND benchmark values MUST remain local relative evidence rather than production SLA
- AND missing local availability of Zarr, PyArrow, safetensors, Rust, or other carrier runtimes MUST
  prevent fresh runtime-support or cross-carrier benchmark claims

#### Scenario: carrier candidates do not become semantic owners

- GIVEN raw mmap, `.npy open_memmap`, Rust mmap or shared memory, safetensors, Arrow IPC mmap, Zarr
  v3, Icechunk, Parquet, or Iceberg are evaluated as hot-path publication carriers
- WHEN their candidate records are validated
- THEN each record MUST state carrier id, candidate role, memory-sharing fit, metadata fit, refresh
  fit, selected or rejected boundaries, required gates, and conclusion
- AND at least one first hot carrier MUST be selected below `HotMatrixPublication`
- AND no carrier candidate MAY claim carrier-level strict `numpy.memmap` upper replacement
- AND Zarr MUST remain a durable governed chunked array carrier rather than the strict same-host
  mmap replacement
- AND raw mmap or `.npy open_memmap` MAY be selected as first hot carrier only while the publication
  protocol remains the semantic upper replacement

#### Scenario: agent capsule keeps proof evidence token-bounded

- GIVEN terminal hot-path proof packs include consumer observations and carrier candidate
  evaluations
- WHEN an agent capsule is built
- THEN it MUST project observation ids, candidate evaluation ids, and selected first-hot carrier ids
  rather than full evidence bodies, raw PoC payloads, benchmark logs, or external source excerpts

### Requirement: DolphinDB Scripts Receive Their Inputs By Name

A DolphinDB script that the adapter runs MUST receive a parameter mapping that is not empty as the
dictionary variable `params` and a sink's data as the table variable `data`, uploaded through the
client before the run and removed from the session after it. The adapter MUST NOT pass a mapping to
the client as a positional argument. A run whose script returns no value MUST be a successful run;
only a caller that needs a value MAY treat a missing one as an error.

#### Scenario: a script without a result succeeds

- GIVEN a DolphinDB script whose last statement assigns a variable or undefines one
- WHEN the adapter runs it
- THEN the run MUST succeed and return no value

#### Scenario: a script reads its parameters by key

- GIVEN a parameter mapping that holds `ddb.target.table`
- WHEN the adapter runs a script with it
- THEN the script MUST read the value as `params["ddb.target.table"]`
- AND after the run the session MUST hold no variable `params`

#### Scenario: the sink hands its rows to the script

- GIVEN a DolphinDB sink with a client and a list of row mappings
- WHEN the sink writes
- THEN its script MUST receive the rows as the table `data`
- AND a read of the target table after the write MUST return those rows

#### Scenario: a sink without rows runs no script

- GIVEN a DolphinDB sink with a client and an empty list of rows
- WHEN the sink writes
- THEN it MUST run no script and report zero rows written

#### Scenario: a source needs a value

- GIVEN a DolphinDB source whose script returns no value
- WHEN the source reads
- THEN the read MUST fail with an error that names the missing result
