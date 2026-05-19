# Delta for data-platform

---

## MODIFIED Requirements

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
- AND provider scheduler execution MUST remain out of scope until a post-LTS runtime adapter,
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

#### Scenario: capability authoring contract exposes lifecycle refs

- GIVEN a current LTS capability pack is projected through catalog, readiness, template, or profile
  check surfaces
- WHEN the capability contract is emitted
- THEN it MUST include subject kinds, required and optional profile fields, supported modes, effect
  levels, proof ids, evidence sink refs, authoring stages, composition refs, validation refs, and
  runtime-plan lowering refs
- AND those refs MUST remain compact projection data rather than executing providers, proofs, or
  target backends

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
