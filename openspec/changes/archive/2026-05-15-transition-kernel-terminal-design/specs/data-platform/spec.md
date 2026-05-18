# Delta for data-platform

---

## ADDED Requirements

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
- AND provider scheduler execution MUST remain out of scope until a follow-up runtime adapter,
  evidence sink, and rollback proof are implemented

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
