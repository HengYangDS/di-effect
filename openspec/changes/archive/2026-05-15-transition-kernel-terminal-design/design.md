# Design: transition-kernel-terminal-design

---

## Fact Boundary

This design was written from the repo-local linked worktree for
`task/transition-kernel-terminal-design` on 2026-05-15. The starting branch is
`task/transition-kernel-terminal-design`, created from current `dev`.

Current `dev` fact:

- `dev` is clean at `9e50d058d chore(release): prepare 0.4.0`.
- `origin/dev`, `origin/master`, local `master`, and local `integration/dev` point at the same
  commit.
- `v0.4.0` is the current release tag at that commit.

Visible worktree fact:

- primary checkout: repo root, branch `dev`, clean;
- integration checkout: linked integration worktree, branch `integration/dev`, clean;
- retained clean task worktree: `task/dual-rail-governance-capability-final-design`;
- retained clean task worktree: `task/fix-coordination-carriers-and-preflight`;
- dirty target-design extraction corpus: `task/target-design-extraction corpus`;
- this design worktree: `task/transition-kernel-terminal-design`.

Control-plane fact:

- the authoritative command is available as `./di-effect` in this environment;
- `di-effect` is not on the shell PATH;
- control-plane status reports dirty-peer readiness blocking because `extraction corpus` is dirty;
- real shared-state mutation and real Chronicle compaction should not proceed while that dirty peer
  remains unresolved;
- creating this design worktree succeeded through the canonical `./di-effect repo task-worktree`
  path and initialized its local control-plane runtime.

Evidence boundary:

- Current implementation truth is taken from tracked `dev` docs and code.
- `task/target-design-extraction corpus` is a extraction corpus of target design and P312 preparation. It is not
  current LTS implementation fact.
- External framework names in extraction corpus are target candidates or selected target roles only after
  the relevant epoch gate. They are not current support claims.

---

## Current Reality

The repository already has the right metaphysics:

```text
tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve
```

The repository also already has the right product shape:

```text
system/governance rail + capability rail over one shared kernel
```

The gap is not intent. The gap is executable closure and experience compression.

Current code is asymmetric:

| Area          | Current fact                                                                  | Consequence                                              |
| ------------- | ----------------------------------------------------------------------------- | -------------------------------------------------------- |
| Core          | `Effect` is pure Reader plus `Result`; `Computation` adds dependency metadata | good execution substrate                                 |
| Governance    | `plan_governance_transition()` builds a plan through injected capabilities    | planning exists; runtime closure is incomplete           |
| Contracts     | governance intent, subject, plan, outcome contracts exist                     | enough to extend into runtime                            |
| Capability    | `PipelineSpec` validates graph/order and lowers to `Computation`              | capability path is more concrete than governance runtime |
| IR            | pipeline/query IR and CAS envelope emission exist                             | current reference for capability artifact lowering       |
| Orchestration | adapter-facing compiled orchestration source exists                           | backend projection pattern exists                        |
| Coordination  | bounded carrier/preflight design exists and implementation branch is retained | mutation-capable governance must wait for closeout       |
| Python        | runtime-floor compatibility remains active under `removed runtime package`               | destructive P312 refactor must be gated                  |

The honest verdict:

1. The repository can support a full capability plus governance architecture.
1. It does not yet implement the full runtime.
1. The most valuable current move is not a code rewrite. It is a precise transition design that
   prevents the next implementation slices from mixing LTS, extraction corpus, and P312 truth.

---

## Terminal Essence

The terminal essence is:

```text
Universal Transition Kernel
```

The repository should become a general system for turning intent into judged transitions:

```text
Intent
  -> Subject
  -> Contract
  -> Artifact
  -> Plan
  -> Effect
  -> Backend
  -> Evidence
  -> Chronicle
  -> Evolution
```

Governance and capability are not separate kernels. They are profiles over the same transition
substrate.

The public user model is deliberately smaller:

```text
Declare -> Compile -> Run -> Prove -> Evolve
```

The internal compiler model is:

```text
author -> normalize -> lower -> bind -> execute -> witness -> chronicle -> evolve
```

This design makes three important reductions:

1. It removes "governance system" as the product boundary. Governance is one rail.
1. It removes "agent framework" as an ontology. Agents are actors over transitions.
1. It removes vendor tools as semantic owners. Tools serve behind role membranes.

---

## Goals / Non-Goals

**Goals:**

- Preserve current current runtime line correctness.
- Define a terminal architecture that can survive destructive future refactoring.
- Make governance and capability equally first-class.
- Make agentic programming a disciplined transition delivery system.
- Reduce token use and context load through cards, capsules, proof selection, and changed scope.
- Make human experience simple without hiding proof or evidence.
- Make package, backend, command, MCP, and UI surfaces replaceable shells.
- Provide a landing route that can be implemented in small judged slices.

**Non-Goals:**

- Do not implement the full runtime in this design change.
- Do not rename packages or raise Python floor on the LTS branch.
- Do not add new root scripts.
- Do not claim SeaTunnel, DolphinDB, Pants, Dagger, CEL, OpenMetadata, OpenLineage, or Temporal
  support beyond what current code and accepted docs prove.
- Do not collapse current retained worktrees without explicit operator approval.

---

## Design Principles

### D0. Kernel First, Shells Second

The only stable semantic chain is:

```text
Tao -> Subject -> Contract -> IR/Artifact -> Transition -> Evidence -> Chronicle -> Evolve
```

Everything else is a shell:

- package names;
- CLI groups;
- MCP resources;
- agent prompts;
- CI jobs;
- workflow engines;
- data engines;
- dashboards;
- notebooks;
- vendor registries.

### D1. Declarations Describe, Effects Execute

Declarations own obligations:

- subject cards;
- contracts;
- specs;
- rules;
- proof seeds;
- role plans;
- dataset, feature, model, backtest, signal, and service contracts.

Effects execute obligations:

- `Result`;
- `Effect`;
- `Computation`;
- injected providers;
- runtime plans;
- backend handlers.

Backends serve effects. Evidence judges backends. Chronicle remembers judged evidence.

### D2. Profiles And Packs Are The Human Boundary

Users should first see:

- profile;
- pack;
- mode;
- proof;
- evidence.

They should not need to understand:

- package topology;
- carrier files;
- provider-specific config;
- control-plane internals;
- Chronicle row schema.

### D3. Agentic Work Is Transition Coordination

Agentic programming is not "bigger prompt plus more tools." It is:

```text
IntentFrame
  -> SubjectGraph
  -> OpenSpecChange
  -> RolePlan
  -> AgentTask
  -> HandoffPacket
  -> ProofSeed
  -> EvidenceBundle
  -> ReviewDecision
  -> ChronicleFact
```

The important new object is the coordinator, not the worker.

### D4. Token Economy Is Architecture

Context cost is a runtime constraint. The system must not rely on loading the whole board, all
handoffs, all docs, or full chat history.

The target context layers are:

| Layer | Size target | Contents                                           | Purpose          |
| ----- | ----------- | -------------------------------------------------- | ---------------- |
| L0    | 1-2 KB      | next action card                                   | immediate action |
| L1    | 4-8 KB      | subject card, role plan, proof seed, allowed paths | safe work        |
| L2    | on demand   | artifact refs, file slices, evidence, trace ids    | deep recovery    |

Any task that cannot be resumed from L0 plus selected L1 is too large or under-specified.

### D5. Proof Graph Before Full Graph

The first graph to productize is not a universal knowledge graph. It is changed-scope proof
selection:

```text
changed files -> subject closure -> proof closure -> evidence bundle
```

This gives immediate speed and token savings while preserving correctness.

---

## Terminal Object Model

| Object            | Meaning                               | LTS owner posture            | Terminal posture           |
| ----------------- | ------------------------------------- | ---------------------------- | -------------------------- |
| `IntentFrame`     | normalized user or system intent      | contracts/tooling docs first | artifact schema            |
| `SubjectCard`     | owner, scope, proof closure, risks    | OpenSpec/metadata docs       | artifact package           |
| `Contract`        | portable obligations                  | `di-effect-contracts`        | `di-effect-artifacts`      |
| `RuleArtifact`    | normalized predicate with source map  | package-owned Python first   | CEL/CUE optional front end |
| `TransitionPlan`  | ordered movement over subjects        | governance contracts         | kernel/control contract    |
| `EffectProgram`   | executable DI+Effect program          | core/governance/data         | runtime package            |
| `BackendBinding`  | selected mechanism behind membrane    | adapters/tooling             | integrations/runtime       |
| `RolePlan`        | actor permissions and stop conditions | control-plane docs/objects   | agents/control artifacts   |
| `HandoffPacket`   | machine-readable continuation         | control-plane state          | artifact contract          |
| `ProofSeed`       | expected acceptance proof             | tests/checks                 | proof package              |
| `EvidenceBundle`  | replayable proof witness              | contracts/tooling            | proof/artifacts            |
| `ChronicleFact`   | judged memory                         | control-plane/Chronicle      | control package            |
| `EvolutionIntent` | compact or repair next transition     | OpenSpec/control-plane       | evolution loop             |

This object model is intentionally small. New nouns require a deletion argument: they must remove a
real old mechanism, cap a cost, or express a missing semantic category.

---

## Rail Model

There are two subject rails:

| Rail              | Owns                                                                      | First concrete proof               |
| ----------------- | ------------------------------------------------------------------------- | ---------------------------------- |
| System/Governance | repo governance, worktrees, control plane, proof, docs, agents, Chronicle | governance transition runtime      |
| Capability        | data, orchestration, AI, observability, security, quant/ML, services      | data/orchestration capability pack |

There are five cross-cutting planes:

| Plane      | Owns                                                   |
| ---------- | ------------------------------------------------------ |
| Semantic   | subjects, contracts, rules, role plans, specs          |
| Execution  | effects, transitions, workflow/job/service runs        |
| Evidence   | tests, lineage, telemetry, quality, provenance, review |
| Projection | CLI, MCP, docs, dashboards, PRs, APIs, portals         |
| Evolution  | compaction, repair, deletion, promotion, migration     |

Agents, MCP, CLI, and IDE are not rails. They are surfaces or actors across both rails.

---

## Package Strategy

### LTS Package Strategy

Under current runtime line, keep the current package array and strengthen ownership in place:

| Package                   | LTS role                                                                    |
| ------------------------- | --------------------------------------------------------------------------- |
| `di-effect-core`          | `Result`, `Effect`, `Computation`, injector, graph, keys, policy primitives |
| `removed runtime package`    | only Python portability boundary                                            |
| `di-effect-stdlib`        | reusable generic support                                                    |
| `di-effect-contracts`     | provider-neutral contracts and transition shapes                            |
| `di-effect-governance`    | governance semantics and transition runtime composition                     |
| `di-effect-data`          | data and capability declarations, metadata, pipeline specs, IR lowering     |
| `di-effect-orchestration` | workflow compilation and adapter-facing orchestration semantics             |
| `di-effect-adapters`      | provider-specific integrations                                              |
| `di-effect-ai`            | model/agent capability semantics, not control-plane authority               |
| `di-effect-observability` | telemetry and observation semantics                                         |
| `di-effect-security`      | security policy and guard semantics                                         |
| `di-effect-surface`       | shared invocation contracts                                                 |
| `di-effect-test`          | proof fixtures and verification helpers                                     |
| `di-effect-tooling`       | repo operations only, shrinking over time                                   |
| `di-effect-cli`           | local human and agent command surface                                       |

LTS rule:

```text
move semantics to canonical owners; do not move packages yet
```

### Terminal Package Strategy

After active landing freeze and a Python `>=3.12` activation gate, destructive repartition can become
correct. The terminal package family should be closer to:

| Package                  | Owns                                                           |
| ------------------------ | -------------------------------------------------------------- |
| `di-effect-kernel`       | `Result`, `Effect`, `Computation`, scope, injector, keys       |
| `di-effect-artifacts`    | contracts, rules, IR, envelopes, schemas, handoffs             |
| `di-effect-runtime`      | planning, execution, caching, resilience, invocation           |
| `di-effect-control`      | Chronicle, transitions, leases, worktrees, OpenSpec bridge     |
| `di-effect-proof`        | proof laws, fixtures, parity, benches, evidence bundles        |
| `di-effect-agents`       | role plans, tools, prompt policy, memory/capsule policy        |
| `di-effect-data`         | dataset, feature, label, lineage, quality, data lowering       |
| `di-effect-flow`         | workflow, state machine, streaming, durable execution lowering |
| `di-effect-integrations` | provider clients and adapters                                  |
| `di-effect-dev`          | build, CI, docsops, env, lint, packaging, codemods             |
| `workspace/apps/*`       | CLI, MCP, console, service wiring                              |

Terminal rule:

```text
package names are proof boundaries, not product names
```

The terminal package split is not allowed on current current runtime line until Gate B.

---

## Agentic Programming Design

### Coordinator

One collaboration session has exactly one coordinator. The coordinator may be human or agent, but
the role is singular because ordering conflicts require one owner.

Coordinator responsibilities:

1. convert ambiguous input into an `IntentFrame`;
1. resolve subjects and proof closures;
1. split work into role-bound tasks;
1. enforce allowed paths and stop conditions;
1. keep handoffs machine-readable;
1. require evidence before memory;
1. close, archive, or evolve residuals.

### Worker Agents

Workers are dynamic roles, not fixed seats:

- intent;
- spec;
- design;
- build;
- verify;
- review;
- knowledge;
- guard;
- ship;
- evolve.

One model may hold more than one role for a small slice, but role authority does not merge. A build
worker's narration is not proof. A reviewer does not own subject meaning. A hosted agent session is
not Chronicle.

### Capsules

Agent context should be generated, not hand-curated. The default capsule set:

| Capsule      | Contents                                           |
| ------------ | -------------------------------------------------- |
| Intent Card  | goal, non-goals, constraints, assumptions          |
| Subject Card | owner, paths, contracts, proof closure, risks      |
| Role Card    | allowed paths, forbidden actions, expected outputs |
| Proof Card   | commands, selection reason, evidence paths         |
| Handoff Card | current diff, proof state, blockers, next action   |
| Review Card  | risk, proof verdict, residuals, recommendation     |

Capsules must point to deeper artifacts instead of embedding full logs.

### Token And Speed Controls

The runtime should optimize for:

- changed-scope proof selection;
- compact subject cards;
- lazy file slices;
- artifact references instead of copied logs;
- proof summaries with replay commands;
- stale-carrier archival;
- bounded board projections;
- worktree-level dirty preflight.

The target is not minimum token count alone. The target is minimum safe context.

---

## Capability Rail Design

The first capability proof is quant/ML because it exercises the full kernel:

```text
DataSource
  -> Dataset
  -> Feature
  -> Label
  -> Training
  -> Model
  -> Backtest
  -> Signal
  -> Portfolio/Risk
  -> Service
  -> Evidence
  -> Chronicle
```

Every object is a governed subject with:

- contract;
- artifact;
- transition;
- proof seed;
- evidence bundle;
- Chronicle fact.

Current LTS should begin from what exists:

```text
PipelineSpec
  -> graph projection
  -> Pipeline/Query IR
  -> CAS envelope
  -> PipelinePlan
  -> CompiledOrchestrationSource
  -> adapter projection
```

Target engines such as SeaTunnel, DolphinDB, OpenMetadata, OpenLineage, OTel, Ray, DuckDB, Polars,
Arrow, Parquet, and Zarr are admitted only through role membranes:

1. what input they consume;
1. what output they emit;
1. what meaning they are forbidden to own;
1. what local mechanism they delete or cap;
1. what proof proves promotion;
1. how to replace or delete them.

Feature store, experiment tracker, model registry, serving backend, and dashboard systems are
projections unless the repo-owned contract and evidence promote them.

---

## Governance Rail Design

The next runtime object is:

```text
GovernanceTransitionRuntime
```

The current LTS implementation composes the safe observe/advise envelope:

```text
intent
  -> resolve subjects
  -> decide reuse
  -> select proof
  -> build plan
  -> build TransitionPlan
  -> build TransitionRun
  -> build EvidenceBundle
  -> build Chronicle-ready TransitionOutcome
  -> optionally invoke injected runtime adapters
  -> merge adapter refs into outcome evidence and metadata
```

The terminal mutation-capable path extends that envelope:

```text
planned outcome
  -> scan current state
  -> mutate or advise
  -> run proof
  -> publish evidence
  -> persist Chronicle fact
  -> publish projections
```

Runtime adapters:

| Adapter               | Purpose                                               |
| --------------------- | ----------------------------------------------------- |
| `SubjectResolver`     | map intent to owner surfaces                          |
| `ReuseDecider`        | record `reuse`, `extend`, `extract`, or `new`         |
| `ProofSelector`       | choose proof closure                                  |
| `StateScanner`        | inspect repo or external project state                |
| `MutationAdapter`     | apply changes in observe, advise, block, or auto mode |
| `ProofRunner`         | execute selected checks                               |
| `EvidencePublisher`   | emit replayable evidence bundle                       |
| `ChroniclePublisher`  | record judged fact                                    |
| `ProjectionPublisher` | update disposable views                               |

Current LTS code only provides the optional ref-emitting adapter invocation boundary for
`StateScanner`, `ProofRunner`, `EvidencePublisher`, `ChroniclePublisher`, and `ProjectionPublisher`,
plus local filesystem-backed observe/advise adapters for bounded state snapshots, explicit proof
command result JSON, `EvidenceBundle` JSON, Chronicle-ready event JSON, and compact projection JSON.
These adapters run only when explicitly injected. The LTS line still does not provide mutation
adapters, rollback, block mode, or auto mode.

Modes:

| Mode    | Behavior                 | LTS promotion condition                             |
| ------- | ------------------------ | --------------------------------------------------- |
| observe | inspect and report       | safe immediately after design                       |
| advise  | propose patch or command | safe with proof seed                                |
| block   | reject unsafe transition | requires coordination preflight closeout            |
| auto    | apply bounded mutation   | requires block mode maturity plus rollback evidence |

The governance package owns semantic composition. CLI, MCP, CI, and tools are surfaces.

---

## External Project Governance

Governance other projects is a profile problem, not a repo-topology export.

The minimum exported pack:

```yaml
ProjectProfile:
  repo_kind: string
  roots: []
  language_constraints: []
  command_surfaces: []
SubjectMap:
  subjects: []
  owners: []
PolicyProfile:
  mode: observe | advise | block | auto
  allowed_interventions: []
ProofProfile:
  commands: []
  changed_scope_strategy: string
EvidenceSink:
  kind: local | chronicle | ci | external
  refs: []
```

This lets `di-effect` govern projects that do not use its package layout, command plane, or docs
taxonomy.

---

## User Experience

The target CLI should eventually feel like:

```text
di-effect do "<intent>"
di-effect transition plan <intent-or-file>
di-effect transition run <plan> --mode observe|advise|block|auto
di-effect transition prove <run>
di-effect memory accept <evidence>
```

Domain-specific entrypoints are projections over the same chain:

```text
di-effect governance apply <project-profile> --mode advise
di-effect capability compile <pack> <spec>
di-effect data run <pipeline-spec> --profile local
di-effect model promote <model-contract> --proof strict
```

Python API shape:

```text
TransitionKernel.declare(...)
TransitionKernel.compile(...)
TransitionKernel.run(..., mode=...)
TransitionKernel.prove(...)
TransitionKernel.evolve(...)
```

The first-contact experience must ask for intent and profile, not package names.

---

## Developer Experience

Implementation rules:

1. contracts before runtime;
1. proof seed before mutation;
1. observe before advise;
1. advise before block;
1. block before auto;
1. current package owners before package moves;
1. generated projections after source proof;
1. one worktree per landing slice.

Developer affordances:

- `Subject Card` generator;
- `IntentFrame` parser;
- `ProofSeed` generator;
- changed-scope proof selector;
- `EvidenceBundle` writer;
- transition dry-run;
- handoff packet writer;
- profile/pack templates;
- failure-to-evolution generator.

---

## Official vs Repo-Local Boundary

Official OpenSpec surfaces reused:

- active change folder under `openspec/changes/transition-kernel-terminal-design/`;
- delta specs under existing live capabilities;
- official OpenSpec validation and archive lifecycle.

Repo-local extensions retained:

- Tao and accepted ADR/BP/DEC authority;
- runtime-floor compatibility policy;
- worktree-first local execution;
- control-plane coordination;
- Chronicle as judged memory;
- command-plane convergence on `di-effect`.

Rejected parallel workflow:

- no new SDD lifecycle;
- no provider-owned agent memory;
- no PR or hosted task state as truth;
- no root `scripts/` revival;
- no package repartition on current LTS;
- no dirty extraction corpus merge.

---

## Epoch Plan

### E0: Current Design And Coordination

Purpose:

- land terminal design;
- avoid overclaiming;
- keep dev clean;
- retain `extraction corpus` as extraction corpus.

Exit criteria:

- OpenSpec design validates;
- worktree handling strategy is explicit;
- follow-up implementation slices are small.

### E1: active landing Freeze

Purpose:

- finish current runtime line;
- close coordination carrier/preflight;
- harden current package owners;
- implement transition contracts and observe/advise runtime.

Exit criteria:

- runtime-floor gates pass;
- control-plane mutation preflight is closed;
- governance runtime supports observe/advise with evidence;
- capability pack compiles through current data/orchestration path;
- current vs target support claims are clean.

### E2: P312 Bridge

Purpose:

- raise Python floor in a fresh branch;
- delete or quarantine runtime-floor compatibility;
- pilot destructive package repartition;
- introduce role membranes for modern frameworks.

Exit criteria:

- one system subject and one capability subject run through the kernel chain;
- no P312 changes backflow to LTS;
- framework pilots have deletion tests and evidence.

### E3: Terminal

Purpose:

- complete package topology;
- promote proof graph and artifact graph;
- productize quant/ML capability pack;
- make external project governance profile-based.

Exit criteria:

- governance and capability run over one transition runtime;
- agents cold-start from capsules;
- proof selection reduces common validation latency;
- Chronicle drives compact evolution;
- package shells match ownership.

---

## Landing Route

### Phase 0: Worktree And Coordination Hygiene

Actions:

1. keep current `dev` clean;
1. retain `extraction corpus` as extraction corpus;
1. decide with operator whether retained clean worktrees stay or close;
1. do not run real Chronicle compaction while dirty peers exist;
1. close coordination carriers and preflight before mutation-capable governance.

Expected effort:

- 0.5 to 1.5 engineering days, depending on retained worktree closeout decisions.

### Phase 1: LTS Transition Contracts

Actions:

1. add or consolidate `TransitionContract`;
1. add `TransitionArtifact` and digest/source refs;
1. add `TransitionPlan`, `TransitionRun`, `TransitionOutcome`;
1. add `EvidenceBundle`;
1. add profile and pack manifest contracts.

Owners:

- `di-effect-contracts`;
- `di-effect-governance`;
- `di-effect-data` for capability-specific contracts.

Expected effort:

- 2 to 4 engineering days.

### Phase 2: Governance Observe/Advise Runtime

Actions:

1. keep `GovernanceTransitionRuntime` as the observe/advise runtime envelope;
1. compose existing planning Effect before any adapter invocation;
1. use the optional adapter boundary for scanner, proof-runner, evidence-publisher,
   Chronicle-publisher, and projection-publisher implementations;
1. implement concrete repo and external-project adapters behind that boundary;
1. keep mutation adapters, block mode, and auto mode behind preflight closeout and rollback proof.

Expected effort:

- 4 to 8 engineering days for a solid first runtime.

### Phase 3: Capability Pack Runtime

Actions:

1. define capability pack manifest;
1. wrap `PipelineSpec` path as first pack;
1. expose compile/run/prove shape;
1. bind evidence bundle to current CAS envelope and orchestration compilation;
1. add current-vs-target gap register for quant/ML.

Expected effort:

- 4 to 8 engineering days for LTS-grade data/orchestration pack.

### Phase 4: Agentic Capsules And Proof Selection

Actions:

1. implement Intent Card, Subject Card, Role Card, Proof Card, Handoff Card;
1. implement changed-scope subject/proof selection;
1. reduce board/default context surfaces;
1. add proof bundle summaries and replay commands;
1. add capsule size checks.

Expected effort:

- 5 to 10 engineering days, with immediate partial value after the first cards.

### Phase 5: External Project Governance

Actions:

1. implement `ProjectProfile`;
1. implement `SubjectMap`;
1. implement `PolicyProfile`;
1. implement `ProofProfile`;
1. implement `EvidenceSink`;
1. test on one non-di-effect project in observe, then advise mode.

Expected effort:

- 5 to 12 engineering days depending on target project diversity.

### Phase 6: P312 Destructive Bridge

Actions:

1. freeze active landing;
1. open fresh post-LTS branch;
1. raise Python floor;
1. delete/quarantine runtime-floor compatibility;
1. split packages by terminal ownership;
1. introduce modern frameworks only through role membranes.

Expected effort:

- 3 to 6 weeks for a high-quality bridge, if LTS foundations are already clean.

---

## Quality Bar

This design is successful only if follow-up implementation can prove:

1. lower context needed for agent cold start;
1. lower changed-scope proof latency;
1. no governance-only bias;
1. no hidden provider memory;
1. no P312 leakage into LTS;
1. no package move without ownership proof;
1. evidence and Chronicle are first-class;
1. quant/ML capability can progress without forking the kernel.

---

## Decisions

### Decision 1: Use Universal Transition Kernel As Terminal Essence

Rationale:

- Tao already defines `Subject`, `Transition`, and `Chronicle` as anchors.
- Current code already has effectful computation and capability lowering.
- The term avoids narrowing the product to governance or data.

Implementation consequence:

- governance and capability become profiles over transition execution;
- agentic delivery becomes transition coordination;
- package topology becomes derived shell.

### Decision 2: Keep Current LTS Package Topology Until Gate B

Rationale:

- ADR-032 keeps runtime floor active.
- Current code and tests are arranged around existing packages.
- `extraction corpus` contains large P312 target changes and is dirty.

Implementation consequence:

- add contracts and runtime slices inside current packages;
- do not physically repartition packages on LTS;
- use terminal package names only as target design.

### Decision 3: Make Coordinator First-Class

Rationale:

- The repeated failure was not lack of workers. It was missing global ordering.
- Control-plane state shows stale peers, handoffs, closeout gaps, and dirty peer blockers.
- Agentic coding needs a singular ordering role per collaboration session.

Implementation consequence:

- add `CollaborationSession`, `CoordinatorDecision`, `RolePlan`, and capsule contracts;
- make handoff and proof closure machine-readable;
- avoid relying on long chat transcripts.

### Decision 4: Start Capability Runtime From Existing Pipeline Path

Rationale:

- `PipelineSpec`, IR emission, CAS envelope, `PipelinePlan`, and orchestration compilation already
  exist.
- A generic capability framework without a working concrete path would add abstraction risk.

Implementation consequence:

- data/orchestration becomes the first capability pack;
- quant/ML contracts are layered over the proven path;
- vendor data engines are membranes, not truth.

### Decision 5: External Governance Is Profile-Based

Rationale:

- Other projects will not share this repository's topology.
- The reusable product is subject resolution, policy/proof profile, evidence, and transition
  runtime, not this repo's docs and command taxonomy.

Implementation consequence:

- implement `ProjectProfile`, `SubjectMap`, `PolicyProfile`, `ProofProfile`, and `EvidenceSink`;
- start in observe mode;
- promote advise/block/auto only with proof and rollback.

---

## Risks / Trade-offs

| Risk                                           | Mitigation                                                                       |
| ---------------------------------------------- | -------------------------------------------------------------------------------- |
| Design is too abstract                         | land contracts and one system plus one capability pilot immediately after design |
| LTS path feels slower than destructive rewrite | avoid breaking runtime-floor line; move destructive work to Gate B                        |
| Capability rail stays theoretical              | first capability pack must reuse existing pipeline/orchestration path            |
| Agent capsules become another doc pile         | enforce size, refs, and replay commands                                          |
| Control-plane state remains too noisy          | close carrier/preflight work before mutation runtime                             |
| Framework enthusiasm adds more centers         | every backend needs a role membrane and deletion test                            |

---

## Open Questions

- Which retained clean worktrees should remain for secondary use, and which should be closed?
- What is the first external project profile to test observe and advise governance?
- Should the first capability pack be named `data-pipeline`, `quant-data`, or kept generic until the
  current-vs-target gap register lands?
- What minimum Chronicle fact schema is needed for evidence bundles without expanding current
  carrier cost?
