## MODIFIED Requirements

### Requirement: Capability Pack LTS Reference Surface Is Discoverable

Current data-platform capability-pack support MUST be discoverable through the shared transition
pack catalog before target backend or provider-platform claims are treated as current support.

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
