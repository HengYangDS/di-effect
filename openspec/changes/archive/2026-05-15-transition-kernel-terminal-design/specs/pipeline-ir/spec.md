# Delta for pipeline-ir

---

## ADDED Requirements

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
