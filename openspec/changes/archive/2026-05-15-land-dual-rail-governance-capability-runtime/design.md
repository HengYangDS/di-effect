# Design: land-dual-rail-governance-capability-runtime

---

## Fact Boundary

This design was first drafted against the `dev` worktree at `c10ff8a9d` on 2026-05-11 and refreshed
against current `dev` at `1367237f5` on 2026-05-13. The local `task/target-design-extraction corpus`
worktree at `718312bd` still contains a large dirty/staged design state. It is evidence and design
input, not a merge unit.

Current `dev` has no active OpenSpec changes before this change. The current `dev` tip includes the
hosted-CI closeout line through `1367237f5 ci: finalize architecture artifacts`. The live package
array still contains 15 packages: `di-effect-core`, `removed runtime package`, `di-effect-stdlib`,
`di-effect-contracts`, `di-effect-governance`, `di-effect-data`, `di-effect-orchestration`,
`di-effect-adapters`, `di-effect-ai`, `di-effect-observability`, `di-effect-security`,
`di-effect-surface`, `di-effect-test`, `di-effect-tooling`, and `di-effect-cli`.

A separate coordination-hardening branch, `task/fix-coordination-carriers-and-preflight` at
`3a1a42a1d`, has landed local fixes for bounded coordination carriers, stale-presence archival,
mutation-disabled projection, dirty-peer preflight, and dry-run Chronicle compaction. It is
implementation evidence for the required coordination precondition, but it is not current `dev` fact
until closeout.

The previous hosted-CI dirty worktree is no longer present in the current worktree list. A new peer
worktree, `task/fix-adr-versioning`, is active with local commit
`8032c833e docs: repair decision record governance` plus additional dirty closeout/archive edits. It
changes ADR/DEC registry, generated docs, decision-record tooling, and decision-record OpenSpec
lifecycle state. That peer must be completed, paused with an explicit marker, or otherwise accounted
for before closeout sequencing and real Chronicle compaction proceed.

The facts below are limited to tracked repository docs/code and the visible local worktrees. I did
not claim to have read external AI chat transcripts outside the repository-visible handoff,
Chronicle, continuity, and extraction corpus artifacts.

---

## Current Reality Summary

The repository is not just a governance system. It is a DI+Effect capability and governance
substrate with two rails:

1. system/governance rail: repo governance, proof, Chronicle, docs, collaboration, policy, worktree,
   MCP, and runtime continuity;
1. capability rail: data, orchestration, AI, observability, security, adapters, and user-facing
   capability semantics.

The current code is asymmetrical:

- The capability rail already has a usable reference path:
  `PipelineSpec -> validation -> Pipeline/Query IR -> CAS/audit envelope -> compiled orchestration
  source -> adapter projection`.
- The governance rail has a strong contract/planning kernel:
  `GovernanceIntent -> GovernanceSubject -> GovernancePlan -> Effect[GovernanceEffectEnv,
  GovernanceError, GovernancePlan]`.
- The governance rail does not yet have a full execution runtime: plan -> scan -> mutate -> prove ->
  persist -> project.

This means the honest current judgment is:

1. the shared kernel idea has landed far enough to guide implementation;
1. full governance runtime is not complete;
1. capability rail support is stronger than governance execution support as of 2026-05-14;
1. current runtime line is still the implementation constraint;
1. extraction corpus contributes target discipline, not current implementation fact;
1. coordination safety must be closed before new mutation-capable governance runtime work is
   promoted.

---

## End State

The current-runtime-compatible end state for this epoch is:

`DI+Effect Capability and Governance Fabric`

The user-facing mental model is:

`Declare -> Compile -> Run -> Prove -> Evolve`

The internal chain is:

`Subject or CapabilitySpec -> Contract -> IR -> Effect/Computation -> RuntimePlan or CompiledSource
-> Adapter or Worker -> Outcome -> Evidence -> Chronicle -> Evolve`

The same chain must apply to both rails:

| Rail              | Authoring object                                       | Compile object                                  | Runtime object                   | Evidence object                                          |
| ----------------- | ------------------------------------------------------ | ----------------------------------------------- | -------------------------------- | -------------------------------------------------------- |
| system/governance | `GovernanceIntent`, repo subject, OpenSpec change      | governance plan and transition contract         | governance transition runtime    | `GovernanceOutcome`, Chronicle event, proof bundle       |
| capability        | `PipelineSpec`, capability spec, service/data contract | Pipeline/Query/Execution IR and compiled source | adapter, engine, service, worker | CAS envelope, lineage/metadata/audit event, proof bundle |

No vendor runtime, command host, portal, scheduler, or AI surface may become the semantic owner of
that chain. They are downstream projections or execution shells.

---

## Evidence Matrix

| Decision                                                                          | Documentation evidence                                                                                                                                                                                                                                                                                         | Code evidence                                                                                                                                                                                                                                                                                                                                           | Resulting design rule                                                                                                                                                           |
| --------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| One kernel, two rails                                                             | `system/tao.md` defines `tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve` and Rail A/Rail B. `docs/operations/blueprint/bp-026-tao-system-full-landing-plan.md` repeats one kernel/two rails. ADR-041 binds package ontology to subject/contract/IR/transition/Chronicle. | Current packages split shared, system, and capability concerns. Governance contracts live under `di_effect_contracts.repo.governance`; data/orchestration live under `di_effect_data` and `di_effect_orchestration`.                                                                                                                                    | Design must not collapse into governance-only or data-only. Both rails share the same lower chain.                                                                              |
| DI+Effect lower kernel remains minimal                                            | ADR-002 defines five layers: Result, Effect, Computation, Registry/Scope, Injector. ADR-003 says the 1.x core provides exactly `Result`, `Effect`, and `Computation`, with IO/State/Reader outside core.                                                                                                       | `di_effect_core.runtime.effect.Effect` is pure Reader+Result composition. `di_effect_core.computation.core.Computation` wraps Effect with dependency/policy metadata. `di_effect_core.injector.variants.core.Injector` owns registry, graph, scope, compile/run.                                                                                        | New governance and capability code should compose with `Effect`, `Computation`, and `Injector`, not invent a second effect algebra.                                             |
| Core computation variants are a current mismatch                                  | ADR-003 explicitly excludes IO/State/Reader variants from core.                                                                                                                                                                                                                                                | `di_effect_core.computation.io`, `reader`, `state`, and `writer` exist and are imported by unit tests and listed in `packages/di-effect-core/README.md`.                                                                                                                                                                                                | Freeze this as residue; do not add new consumers. Follow-up must remove, relocate, or reclassify these modules through OpenSpec and tests.                                      |
| Governance is planning kernel, not full runtime                                   | BP-025 says the DI+Effect governance-kernel slice is planning-only and leaves mutation, proof execution, Chronicle persistence, and projection publishing open.                                                                                                                                                | `di_effect_governance.kernel.effects.GovernanceEffectEnv` injects resolver/decider/proof-selector/validator only. `plan_governance_transition()` returns `Effect[..., GovernancePlan]`. `GovernanceOutcome` is ready for Chronicle projection but writes nothing.                                                                                       | Implement `GovernanceTransitionRuntime` as the next rail-A slice: plan -> scan -> mutate -> prove -> persist -> project.                                                        |
| Capability rail already has a gold path                                           | ADR-034 defines immutable `PipelineSpec`/`StepSpec`. ADR-035 defines adapter contract and compiled orchestration source. ADR-037 defines IR, audit envelope, and CAS. The data IR guide says Pipeline IR/CAS/envelope is implemented and IR-first adapters are planned.                                        | `PipelineSpec` validates graph/order and converts steps to `Computation`. `emit_pipeline_ir()` writes pipeline/query IR plus envelope to CAS. `PipelineCompiler.compile_spec()` emits IR and returns `PipelinePlan`. `compile_orchestration_source()` returns `CompiledOrchestrationSource`. `OrchestrationAdapter.export()` consumes compiled sources. | Capability rail should be productized around the existing compiler/lowering path before adding new tool centers.                                                                |
| current runtime line constrains implementation                                    | ADR-032 defines `removed runtime package` as Python portability boundary. Rules require pre-floor Python-3.13 syntax, no future annotations, and typing-based generics. The portability matrix lists backport and API restrictions.                                                                            | `.config/tooling/repo/runtime-floor-policy.toml` encodes policy. `runtime-floor.py` check parses with `feature_version=6` when possible and rejects PEP 604/585 and future annotations. `removed_runtime_namespace.runtime.attrs` supplies attrs wrappers.                                                                                              | Current implementation must stay current-runtime-compatible. P312 target choices stay target design until gate activation.                                                      |
| Command plane and root scripts must stay converged                                | Active directive `repo.command_plane_convergence` says public entrypoint is `di-effect` and former top-level `scripts` tree must not be recreated. `rules/agents/directives/active.md` says use `di-effect ...` and avoid noncanonical aliases.                                                                | `di-effect repo task-worktree create` exists and created this task worktree. `di-effect repo task-branch ...` owns task branch closeout/export. Superseded planning corpus added `scripts/checks/check_data_platform_target_contract.py`, which conflicts with the active root-script retirement rule.                                                  | Absorb the target-checker idea only as package-owned `di-effect repo check ...` behavior in a follow-up, not as root `scripts/*`.                                               |
| Superseded planning corpus truth classes are useful, but P312 is not current fact | Superseded planning corpus `docs/README.md` defines `current-active`, `program-active`, `target-design`, and `archive-only`. BP-031 separates E0/E1 active landing from E2/E3 P312 and says ADR-042 is target-design until Gate B. ADR-042 itself states it is not current implementation fact.                | Current `dev` does not contain ADR-042, BP-031, the data-platform reality/gap register, `tools/seatunnel`, `tools/openmetadata`, `pants.toml`, or Dagger config. Current code remains current-runtime-compatible and uses Typer, attrs, and current package array.                                                                                      | Import truth-class/epoch/gap-register discipline. Do not import Python 3.12-only stack, package repartition, or selected target tools as active support claims.                 |
| External project governance should be a profile/pack layer                        | DEC-009 defines worktree-first mutation and `dev` as coordination root. Tao/BP-026 define subject, transition, Chronicle, and proof.                                                                                                                                                                           | Governance contracts are provider-neutral: `GovernanceIntent`, `GovernanceSubject`, `GovernancePlan`, `GovernanceOutcome`. Chronicle normalization and task execution helpers live in tooling/contracts.                                                                                                                                                | Governance of other projects should use `ProjectProfile`, `SubjectMap`, `ProofProfile`, `PolicyProfile`, and `EvidenceSink` adapters rather than copying this repo's internals. |
| Closeout must respect live peer worktrees                                         | DEC-009 and active agent rules make `dev` the coordination root and require linked task worktrees for tracked changes.                                                                                                                                                                                         | Current worktree state shows `task/fix-adr-versioning` has a local decision-record governance commit plus dirty closeout/archive edits. `task/fix-coordination-carriers-and-preflight` is clean but not merged.                                                                                                                                         | Do not run real Chronicle compaction or promote mutation-capable governance until dirty peer state is resolved and coordination preflight lands.                                |

---

## Design Decisions

### D1. Keep the 15-package LTS topology for this epoch

The current current runtime line design should strengthen the existing package array instead of
performing the P312 repartition now. The target package family in extraction corpus is useful only
after Gate B.

Implementation consequence:

- add no new package families for P312 names;
- move semantics toward existing owners;
- use contracts/governance/data/orchestration/tooling boundaries as they exist on 2026-05-14;
- reduce `tooling` semantic ownership gradually, not by large physical package moves in this design
  slice.

### D2. Define one dual-rail runtime grammar

Both rails use the same grammar:

`Declare -> Compile -> Run -> Prove -> Evolve`

For system/governance, `Declare` is an intent/change/subject map. For capability, `Declare` is a
capability spec such as `PipelineSpec` or a future service/data contract. The lower steps converge:
contract, IR, Effect/Computation, runtime plan, adapter/worker, evidence, Chronicle.

### D3. Close governance runtime through adapters, not a monolithic control plane

The next governance implementation should introduce a small runtime object, not a giant package
rewrite:

- `GovernanceTransitionRuntime`
- `SubjectResolver`
- `TransitionPlanner`
- `MutationAdapter`
- `ProofRunner`
- `ChroniclePublisher`
- `ProjectionPublisher`

The runtime composes existing `plan_governance_transition()` with injected adapters. Each adapter is
replaceable and testable. The governance package owns semantics; tooling and CLI own command-plane
execution and presentation.

### D4. Productize capability rail from the data/orchestration gold path first

Capability output should begin with the already-real data path:

- `PipelineSpec`
- graph projection and metadata validation
- Pipeline/Query IR
- CAS/audit envelope
- `PipelinePlan`
- `CompiledOrchestrationSource`
- `OrchestrationAdapter`

This gives the repo a concrete, working pattern for other capabilities instead of inventing a
generic capability framework without a proven path.

### D5. Represent external project governance as profiles and packs

The easiest and most correct export shape is not "install di-effect's entire repo governance system
into another project." It is a governed profile pack:

- `ProjectProfile`: repo kind, roots, language/tool constraints, command surfaces
- `SubjectMap`: what subjects exist and who owns them
- `PolicyProfile`: observe/advise/block/auto mode and allowed interventions
- `ProofProfile`: how to prove changes in that project
- `EvidenceSink`: local files, Chronicle, CI artifacts, or external evidence store

This can govern other projects without requiring them to adopt the full di-effect topology.

### D6. Keep target design explicit and non-current

The extraction corpus P312 target is valuable because it names selected centers such as SeaTunnel,
DolphinDB, OpenMetadata, OpenLineage, OpenTelemetry, Temporal, Dagger, Pants, and Python `>=3.12`.
Under current current runtime line, those are not current implementation facts. The current branch
may add gap registers, target markers, and proof obligations. It may not claim those centers are
supported before code and gates exist.

### D7. Make developer and user experience boring

Users should not need to understand every internal package before doing useful work. The public
surface should remain:

- author a governed intent or capability spec;
- compile it;
- run or project it through `di-effect`;
- inspect proof/evidence;
- let Chronicle-driven evolution identify the next correction.

Internal complexity belongs in contracts, IR, effects, adapters, and proof lanes. Public commands
and guides should expose the smallest stable sequence.

### D8. Treat profiles and packs as the user-facing boundary

The dual-rail system should be powerful internally, but the exported shape should be small:

- governance users choose a `ProjectProfile`, `SubjectMap`, `PolicyProfile`, `ProofProfile`, and
  `EvidenceSink`;
- capability users choose a capability pack and author one declarative spec;
- advanced runtime and adapter choices are profile fields, not first-contact concepts;
- default profiles must support observe/advise before block/auto behavior.

This keeps external project governance and capability authoring from requiring users to learn the
repo's whole ontology before getting value.

### D9. Land coordination closure before mutation-capable governance

The coordination failure mode exposed a real runtime prerequisite: mutation-capable governance
cannot be trustworthy if live carriers are unbounded or if peer worktree dirtiness is invisible.

Implementation consequence:

- close out the coordination carrier/preflight fix before any governance runtime slice can enter
  block or auto mode;
- keep real Chronicle compaction behind dirty-peer checks;
- let observe/advise runtime work proceed as design and code, but do not promote mutation behavior
  while coordination preflight is known to be incomplete on `dev`.

---

## Experience Contract

The public experience should be:

`di-effect <domain> declare/compile/run/prove/evolve`

The exact command names can evolve, but the experience invariant is fixed:

1. users declare intent or capability, not internal package wiring;
1. the command plane resolves the subject/profile/pack automatically;
1. compile output is inspectable and stable;
1. run mode is explicit: observe, advise, block, or auto;
1. proof and evidence are shown as first-class output;
1. Chronicle/evidence drives the next correction without asking users to inspect every carrier file.

The Python API should mirror the same shape:

- `GovernanceTransitionRuntime.run(intent, profile, mode=...)`
- `CapabilityPack.compile(spec, profile=...)`
- adapter and evidence sinks are injected dependencies, not global state.

This is the lowest-cognitive-load shape that still preserves capability, governance, proof,
replaceability, and performance. It hides topology, not semantics.

---

## Current Gaps

### Governance runtime gap

Current governance code builds plans. It does not execute mutation, run proofs, write Chronicle, or
publish projections through one Effect runtime. This is the highest-priority rail-A gap.

### Capability pack gap

The data/orchestration path is strong, but the repo does not yet expose a single capability-pack
model that says how data, AI, observability, security, and future service packs declare subjects,
contracts, proofs, and evidence.

### Target-truth gap

Current `dev` lacks extraction corpus truth classes and gap-register docs. This encourages readers
to treat future target docs or old data-platform docs as current implementation truth.

### Core algebra mismatch

ADR-003 says advanced IO/State/Reader variants belong outside core, but current core still ships
`IO`, `Reader`, `State`, and `Writer` modules. That is a real standardization defect.

### Tooling ownership pressure

`di-effect-tooling` still owns a large amount of repo-control and automation code. ADR-041 says
governance semantics should live in governance/contracts while tooling should narrow to operations.
That migration is not complete.

### Thin package gap

`di-effect-ai`, `di-effect-observability`, `di-effect-security`, and `di-effect-surface` are thin
relative to the final dual-rail ambition. They should become capability/support packs over the same
contract/IR/evidence model rather than independent mini-frameworks.

---

## Retired Extraction Corpus Absorption Ledger

Absorb now:

- truth classes: `current-active`, `program-active`, `target-design`, `archive-only`
- epoch/gate discipline: active landing before P312, P312 target only after activation
- current-vs-target gap register pattern
- target-doc guard/check idea, but converted into a package-owned `di-effect repo check ...`
  follow-up
- quant platform semantic lowering insight: di-effect is the lowering governor, evidence system, and
  replaceability guardrail

Do not absorb now:

- Python `>=3.12` as current implementation floor
- msgspec, Cyclopts, basedpyright, Pants, Dagger, or P312-only tooling as current implementation
- root `scripts/checks/*`
- extraction corpus dirty worktree wholesale
- target package repartition and renames
- SeaTunnel/OpenMetadata support claims without tracked code, tools, and proof

---

## Implementation Roadmap

### Phase 0: Evidence and OpenSpec lock

Goal: make future work fact-grounded and reviewable.

Deliverables:

- this OpenSpec change
- evidence matrix
- current-vs-target gap ledger
- extraction corpus absorption ledger
- spec deltas
- explicit coordination precondition for mutation-capable governance runtime follow-up work

Quality bar:

- OpenSpec completeness passes;
- runtime-floor check passes for changed files;
- no root scripts or P312-current-fact claims are introduced.

Estimated effort: 0.5-1 day.

Closeout note: this design can be reviewed while a peer worktree is dirty, but coordination closeout
and real Chronicle compaction should wait until `task/fix-adr-versioning` is complete, explicitly
paused, or otherwise accounted for.

### Phase 1: Governance transition runtime MVP

Goal: convert planning-only governance into observe/advise runtime.

Deliverables:

- `GovernanceTransitionRuntime`
- filesystem/repo subject resolver adapter
- proof selector adapter over existing policy/runbook surfaces
- Chronicle event builder/publisher adapter with dry-run mode
- CLI command that can plan and advise without mutating
- default project profile for this repository

Quality bar:

- focused tests for success/failure channels;
- Chronicle event shape tests;
- no direct mutation in observe/advise mode;
- current-runtime-compatible code.

Estimated effort: 3-5 days.

### Phase 2: Governance block mode and proof execution

Goal: allow governance to block unsafe changes and persist evidence.

Precondition: coordination carrier/preflight fixes are closed into `dev`, peer dirty-worktree
blocking is active, and real Chronicle compaction has either been executed safely or explicitly
deferred with a bounded reason.

Deliverables:

- proof runner adapter
- proof bundle contract
- Chronicle persistence integration
- projection publisher for reports/read models
- mode policy: observe, advise, block, auto

Quality bar:

- failing proof blocks block-mode transitions;
- Chronicle contains judged facts;
- read models derive from Chronicle/evidence, not separate truth.

Estimated effort: 1-2 weeks.

### Phase 3: Capability pack unification

Goal: make capability rail first-class without weakening the existing data path.

Deliverables:

- capability pack manifest contract
- data capability pack over current `PipelineSpec`/IR path
- AI/observability/security support-pack classification
- current-vs-target data-platform gap register in active docs

Quality bar:

- existing data/orchestration tests continue to pass;
- no vendor runtime becomes semantic owner;
- docs distinguish current support from target selections.

Estimated effort: 1-2 weeks for the foundation, longer for rich packs.

### Phase 4: External project governance profiles

Goal: govern other projects through profiles instead of topology copying.

Deliverables:

- `ProjectProfile`
- `SubjectMap`
- `PolicyProfile`
- `ProofProfile`
- `EvidenceSink`
- adapter over arbitrary target repo roots
- starter profile templates for at least one Python package repo and one data/quant project

Quality bar:

- supports observe/advise first;
- never assumes the target project uses di-effect package topology;
- evidence can be stored locally or projected.

Estimated effort: 1-2 weeks after Phase 1 runtime exists.

### Phase 5: Semantic ownership compaction

Goal: reduce long-term maintenance cost.

Deliverables:

- move governance semantics out of tooling where appropriate;
- keep tooling as operations/command implementation;
- retire duplicate policy/evidence/task/chronicle surfaces;
- address ADR-003 core computation mismatch.

Quality bar:

- no forwarding shells or aliases;
- no compat surfaces outside `removed runtime package`;
- convergence-shape and agent-directive checks pass.

Estimated effort: multi-week incremental program.

### Phase 6: P312 activation only after gate

Goal: start destructive modernization only after active landing freeze.

Deliverables:

- explicit P312 activation change
- Python floor flip
- target docs promoted from target-design to program-active
- possible adoption of Python 3.12+ tooling and package repartition

Quality bar:

- no mixed runtime-floor/P312 branch semantics;
- fresh branch from post-active landing `dev`;
- current-vs-target gaps remain explicit.

Estimated effort: separate multi-week/month program, not part of current LTS landing.

---

## Workload And Quality Forecast

The full terminal design cannot be landed as one high-quality small patch. The high-quality path is
slice-based:

- fact-grounded design and spec lock: 0.5-1 day
- governance observe/advise runtime MVP: 3-5 days
- block mode, proof execution, Chronicle persistence: 1-2 weeks
- external project governance profiles: 1-2 weeks after runtime MVP
- capability pack/data-platform first-class support: 2-4 weeks for a serious slice
- P312 destructive modernization: separate multi-week/month program

The expected outcome after the LTS program is not "everything is terminal." The expected outcome is:

1. one coherent dual-rail mental model;
1. a real governance runtime instead of planning-only governance;
1. a productized capability rail grounded in current code;
1. external project governance by profiles;
1. runtime-floor compatibility preserved;
1. P312 target work cleanly gated instead of mixed into current truth.

---

## Open Questions

- Should the ADR-003 mismatch be fixed before or after the governance runtime MVP? My current
  recommendation is after the runtime MVP unless tests show the mismatch blocks the design.
- Should external project governance be packaged first as a CLI profile surface or a Python API
  surface? My current recommendation is CLI/profile first, Python API second.
- Should the first capability pack be data-only or data plus observability? My current
  recommendation is data-only first, with observability as evidence/projection support.
