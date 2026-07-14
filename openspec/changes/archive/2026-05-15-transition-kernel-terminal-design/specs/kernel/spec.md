# Delta for kernel

---

## ADDED Requirements

### Requirement: Kernel Defines One Universal Transition Substrate

The repository kernel MUST define governance and capability work as profiles over one transition
substrate rather than as separate semantic kernels.

#### Scenario: governance and capability share the same transition chain

- GIVEN a governance transition or a capability transition is authored
- WHEN the transition is normalized for planning, execution, proof, or memory
- THEN it MUST be explainable through:
  `intent -> subject -> contract -> artifact or IR -> plan -> Effect or Computation -> backend ->
  evidence -> Chronicle -> evolution`
- AND governance and capability distinctions MUST describe subject ownership and profile behavior
  rather than separate metaphysics

#### Scenario: public experience compresses internal topology

- GIVEN a user wants to govern a repo, govern another project, or run a capability pack
- WHEN they enter through CLI, MCP, docs, or Python API
- THEN the primary experience MUST be expressible as `Declare -> Compile -> Run -> Prove -> Evolve`
- AND package topology, carrier files, and backend-specific payloads MUST remain advanced inspection
  surfaces rather than first-contact concepts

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
- AND scanner, proof, evidence, Chronicle, and projection execution MUST remain not executed unless
  explicit observe/advise runtime adapters are injected and return refs

#### Scenario: external project governance has a command-plane entrypoint

- GIVEN an external governance profile is stored as a local JSON document
- WHEN `repo governance external-run` is invoked in observe or advise mode
- THEN the command MUST load the external profile, run the external governance runtime, and emit a
  structured outcome summary
- AND filesystem-backed scanner, proof, evidence, Chronicle, and projection adapters MUST run only
  when explicitly requested by the operator

### Requirement: Current Epoch Keeps LTS Topology Separate From Terminal Topology

The kernel MUST keep current runtime line implementation truth separate from P312 terminal target
design until an explicit activation gate changes the Python floor and package topology.

#### Scenario: terminal package names stay target design before Gate B

- GIVEN a design names terminal packages such as `di-effect-kernel`, `di-effect-artifacts`,
  `di-effect-control`, `di-effect-proof`, `di-effect-agents`, or `di-effect-dev`
- WHEN current LTS implementation work is planned
- THEN those names MUST remain target design
- AND the current implementation MUST keep using existing package owners unless a governed
  current-runtime-compatible slice moves semantics without changing the Python floor

#### Scenario: target frameworks do not become LTS support claims

- GIVEN target design names modern backends or frameworks such as Pants, Dagger, CEL, CUE,
  SeaTunnel, DolphinDB, OpenMetadata, OpenLineage, or a Python `>=3.12` toolchain
- WHEN docs, specs, CLI output, or tests describe current support
- THEN they MUST classify those choices as target design, pilot, or membrane candidates unless
  current code and proof show active support
- AND current runtime floor code MUST NOT depend on P312-only syntax or APIs

### Requirement: Terminal Objects Require Evidence And Deletion Arguments

New first-class kernel objects MUST either preserve an existing anchor, remove an older mechanism,
cap a real cost, or express a missing semantic category with executable proof.

#### Scenario: new object proposal records deletion or cost reduction

- GIVEN a design proposes a durable object such as `RolePlan`, `HandoffPacket`, `EvidenceBundle`,
  `ArtifactEnvelope`, or `ProjectProfile`
- WHEN the object is added to kernel, contracts, governance, capability, or agent surfaces
- THEN the proposal MUST state what complexity, carrier, prompt context, runtime duplication, or
  backend coupling the object removes or caps
- AND the object MUST include an owner and proof closure before implementation promotion

### Requirement: Governance Runtime Completeness Is Not Overclaimed

The kernel MUST distinguish planning support from full governance runtime support.

#### Scenario: planning Effect does not imply full runtime

- GIVEN governance code can build a `GovernancePlan`
- WHEN docs, CLI output, or design artifacts describe governance support
- THEN they MUST NOT claim complete runtime support until scanning, mutation or advice, proof
  execution, evidence publication, Chronicle persistence, and projection publication have a governed
  path
- AND observe, advise, block, and auto modes MUST be described separately

#### Scenario: observe and advise planning envelope is labeled as incomplete runtime

- GIVEN a governance runtime can lower a `GovernancePlan` into `TransitionPlan`, `TransitionRun`,
  `EvidenceBundle`, and `TransitionOutcome` records
- WHEN that runtime has no explicit scanner, proof-runner, Chronicle-writer, or projection-publisher
  adapters injected
- THEN its output MUST record the runtime scope as planning
- AND it MUST explicitly mark mutation and proof execution as not executed
- AND block or auto behavior MUST remain unsupported until coordination preflight and rollback
  evidence are closed

#### Scenario: optional observe and advise adapters remain explicit and ref-based

- GIVEN a governance runtime has explicit scanner, proof-runner, evidence-publisher,
  Chronicle-publisher, or projection-publisher adapters injected
- WHEN observe or advise planning succeeds
- THEN adapter invocation MUST happen only after the planning outcome exists
- AND adapter outputs MUST be represented as refs merged into the evidence bundle, run backend refs,
  and outcome metadata
- AND missing adapters MUST preserve planning-only behavior
- AND concrete IO adapters MUST run only when explicitly injected and MUST return replayable refs to
  the produced evidence
- AND filesystem-backed adapters MUST stay bounded to state snapshots, explicit proof command
  results, evidence bundle JSON, Chronicle-ready event JSON, and projection JSON
- AND injected adapters MUST NOT enable mutation, block mode, auto mode, rollback, or provider
  persistence as default runtime behavior
