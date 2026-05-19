# Delta for kernel

---

## MODIFIED Requirements

### Requirement: Profiles And Packs Are The Runtime Context Boundary

The repository kernel MUST let governance and capability transitions resolve human-facing profile
and pack context without requiring users to understand package topology or backend ownership.

#### Scenario: runtime context resolves without changing transition semantics

- GIVEN a transition plan has already been built from a governance or capability declaration
- WHEN a profile or pack manifest is applied
- THEN the runtime context MAY resolve mode, profile id, pack id, proof ids, command refs, evidence
  sink refs, owner surfaces, and metadata
- AND it MUST NOT replace the underlying transition contract, artifact hashes, or semantic subject
  ownership

#### Scenario: profile and pack contracts stay provider-neutral

- GIVEN a governance pack or capability pack is presented to a user, CLI, MCP, or agent surface
- WHEN the pack is normalized for runtime planning
- THEN its manifest MUST name repository-owned subject kinds, contract ids, owner surfaces,
  entrypoint refs, default mode, proof ids, and metadata
- AND provider-specific engines or portals MUST remain downstream bindings rather than profile or
  pack truth

#### Scenario: external project governance compiles into transition profile context

- GIVEN an external project has a project profile, subject map, policy profile, proof profile, and
  evidence sink
- WHEN the project is prepared for governance runtime planning
- THEN those rows MUST project into the shared transition profile contract with profile id, roots,
  subject refs, mode, allowed interventions, proof ids, proof commands, evidence sink refs, and
  metadata
- AND the projection MUST NOT scan, mutate, execute commands, or write evidence by itself

#### Scenario: external project governance reaches observe planning runtime

- GIVEN an external governance profile has roots, subject ids, owner surfaces, proof commands, and
  evidence sink refs
- WHEN the profile is run in observe or advise mode
- THEN the runtime MUST build a governance intent, resolve profile-backed subjects, apply the
  transition profile, select replay commands, and return a transition outcome
- AND the runtime MUST continue to mark mutation as not executed
- AND scanner, advice, proof, evidence, Chronicle, and projection execution MUST remain not executed
  unless explicit observe/advise runtime adapters are injected and return refs

#### Scenario: external project governance has a command-plane entrypoint

- GIVEN an external governance profile is stored as a local JSON document
- WHEN `repo governance external-run` is invoked in observe or advise mode
- THEN the command MUST load the external profile, run the external governance runtime, and emit a
  structured outcome summary
- AND filesystem-backed scanner, advice, proof, evidence, Chronicle, and projection adapters MUST
  run only when explicitly requested by the operator

### Requirement: Governance Runtime Completeness Is Not Overclaimed

The kernel MUST distinguish planning support from full governance runtime support.

#### Scenario: observe and advise planning envelope is labeled as incomplete runtime

- GIVEN a governance runtime can lower a `GovernancePlan` into `TransitionPlan`, `TransitionRun`,
  `EvidenceBundle`, and `TransitionOutcome` records
- WHEN that runtime has no explicit scanner, advice-producer, proof-runner, Chronicle-writer, or
  projection-publisher adapters injected
- THEN its output MUST record the runtime scope as planning
- AND it MUST explicitly mark mutation and proof execution as not executed
- AND block or auto behavior MUST remain unsupported until coordination preflight and rollback
  evidence are closed

#### Scenario: optional observe and advise adapters remain explicit and ref-based

- GIVEN a governance runtime has explicit scanner, advice-producer, proof-runner,
  evidence-publisher, Chronicle-publisher, or projection-publisher adapters injected
- WHEN observe or advise planning succeeds
- THEN adapter invocation MUST happen only after the planning outcome exists
- AND adapter outputs MUST be represented as refs merged into the evidence bundle, run backend refs,
  and outcome metadata
- AND missing adapters MUST preserve planning-only behavior
- AND concrete IO adapters MUST run only when explicitly injected and MUST return replayable refs to
  the produced evidence
- AND filesystem-backed adapters MUST stay bounded to state snapshots, advice JSON, explicit proof
  command results, evidence bundle JSON, Chronicle-ready event JSON, and projection JSON
- AND injected adapters MUST NOT enable mutation, block mode, auto mode, rollback, or provider
  persistence as default runtime behavior

### Requirement: Gate A Runtime Payloads Are Stable And Honest

Gate A transition runtime outputs MUST expose stable schema identity, compact summary support, and
explicit unsupported-mode posture without implying mutation, block, auto, or rollback support.

#### Scenario: external governance JSON carries Gate A posture

- GIVEN an external governance profile is run through observe or advise mode
- WHEN `di-effect repo governance external-run` emits JSON
- THEN the payload MUST include a Gate A schema version
- AND it MUST preserve run id, plan id, profile id, subject ids, backend refs, evidence refs, and
  advice refs when present
- AND it MUST include runtime support flags that mark mutation, block, auto, and rollback as
  unsupported unless those capabilities are implemented by a post-LTS governed change
- AND it MUST state whether advice production and proof execution actually ran through injected
  adapters

#### Scenario: summary output stays compact and evidence-oriented

- GIVEN a user or agent requests compact output
- WHEN `di-effect repo governance external-run --output summary` completes
- THEN the command MUST emit a bounded summary with schema, status, profile, mode, subjects,
  evidence-ref count, mutation execution state, advice production state, and proof execution state
- AND it MUST reference evidence by path rather than embedding full evidence payloads

#### Scenario: filesystem adapter payloads identify their schema

- GIVEN filesystem runtime adapters write state, advice, proof, evidence, Chronicle-ready event, or
  projection JSON
- WHEN those files are inspected outside the running process
- THEN each file MUST include a schema version for its adapter payload type
- AND that schema version MUST NOT imply provider persistence or mutation support
