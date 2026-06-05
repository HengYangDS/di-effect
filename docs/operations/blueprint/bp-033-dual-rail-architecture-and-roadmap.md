---
Status: active
Date: 2026-05-18
---

# Dual-Rail Architecture And Roadmap

- **Status**: Active
- **Last Updated**: 2026-05-18
- **Reference map**: [Blueprint Index](README.md)

## Fact Boundary

This blueprint is the current-LTS architecture and implementation roadmap for the branch where
kernel-convergence has already merged into `dev`, plus the governed terminal target beyond that
support boundary.

It is deliberately split into two claims:

1. **Current LTS authority**: what the repository already implements or normatively requires under
   the active Python 3.12+ support contract.
1. **Terminal target design**: what the system should become after governed activation gates,
   including the P312 and target-backend material preserved from the retired design-prep quarry.

`task/kernel-convergence-design-prep` is no longer a current linked worktree or branch. Its prior
quarry material is preserved only through tracked ledgers, archived OpenSpec evidence, and the
blueprint account. The terminal queue reports zero current-LTS actionable slices and 302 post-LTS
deferred entries. That material can inform design, but current implementation claims must still be
supported by tracked `dev` docs plus tracked `dev` code. The post-LTS material is now expected to
flow through the read-only deferred pack ledger rather than through prompt history or direct
design-prep mutation.

Current support for external project governance and quant/data-platform scenarios is therefore:

1. profile-driven declaration, planning, explanation, readiness, run projection, workcell/capsule
   projection, and explicit local filesystem proof/evidence closure; and
1. no provider execution, provider persistence, mutation, rollback, block mode, auto mode, or target
   data-engine execution unless a post-LTS governed slice implements and proves those capabilities.

## What `di-effect` Is

`di-effect` is not merely a governance tool and not merely a data platform framework.

It is a dual-rail capability system over one shared Tao/Subject/Transition/Chronicle kernel:

```text
tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve
```

The irreducible product model exposed to humans, agents, CLI, MCP, and future UI surfaces is:

```text
Declare -> Compile -> Run -> Prove -> Evolve
```

The internal execution model is:

```text
profile or subject spec
  -> pack manifest
  -> contract
  -> IR or artifact
  -> Effect or Computation
  -> transition plan
  -> controlled run
  -> evidence bundle
  -> Chronicle-ready event
  -> workcell or capsule
  -> evolution decision
```

The essence is **governed capability execution**:

1. DI injects environment capabilities instead of hard-coding providers, filesystem state, proof
   runners, scanners, metadata stores, or remote surfaces.
1. Effect/Computation composes typed, context-dependent transitions with explicit success and
   failure channels.
1. Contracts and IR keep semantics stable while packages, CLI, MCP, providers, workers, and
   projections change.
1. Evidence plus Chronicle decide what actually happened.
1. Workcells and capsules make the same result cheap for humans and agents to consume.

## Evidence Map

Every decision below is supported by at least one current tracked documentation authority and one
current tracked code or configuration authority.

| Decision                                                                                        | Documentation evidence                                                                                                                                                                                                                                   | Code or configuration evidence                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| ----------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| One kernel governs both rails.                                                                  | [`system/tao.md`](../../../system/tao.md), [BP-023](bp-023-subject-transition-kernel-blueprint.md), [ADR-039](../../adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md)                                        | [`openspec/specs/kernel/spec.md`](../../../openspec/specs/kernel/spec.md), [`packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/context/profiles.py`](../../../packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/context/profiles.py)                                                                                                                                                                                                                                                                                                      |
| DI+Effect is the implementation direction, not a prose metaphor.                                | [BP-025](bp-025-kernel-convergence-and-residue-erasure.md), [`openspec/specs/kernel/spec.md`](../../../openspec/specs/kernel/spec.md)                                                                                                                    | [`packages/di-effect-core/src/di_effect_core/runtime/effect.py`](../../../packages/di-effect-core/src/di_effect_core/runtime/effect.py), [`packages/di-effect-core/src/di_effect_core/computation/core.py`](../../../packages/di-effect-core/src/di_effect_core/computation/core.py), [`packages/di-effect-governance/src/di_effect_governance/kernel/effects.py`](../../../packages/di-effect-governance/src/di_effect_governance/kernel/effects.py)                                                                                                                                             |
| Governance is current-LTS planning plus observe/advise envelope, not complete mutation runtime. | [BP-025](bp-025-kernel-convergence-and-residue-erasure.md), [`openspec/specs/kernel/spec.md`](../../../openspec/specs/kernel/spec.md)                                                                                                                    | [`packages/di-effect-governance/src/di_effect_governance/kernel/runtime.py`](../../../packages/di-effect-governance/src/di_effect_governance/kernel/runtime.py), [`packages/di-effect-governance/src/di_effect_governance/kernel/adapters/runtime.py`](../../../packages/di-effect-governance/src/di_effect_governance/kernel/adapters/runtime.py)                                                                                                                                                                                                                                                |
| Explicit local filesystem apply closure exists and is intentionally bounded.                    | [BP-027](bp-027-dual-rail-transition-runtime-closure.md), [`openspec/specs/kernel/spec.md`](../../../openspec/specs/kernel/spec.md)                                                                                                                      | [`packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/profile_flow/runtime/local_filesystem.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/profile_flow/runtime/local_filesystem.py), [`packages/di-effect-governance/src/di_effect_governance/kernel/adapters/filesystem/proof.py`](../../../packages/di-effect-governance/src/di_effect_governance/kernel/adapters/filesystem/proof.py)                                                                                                                                                |
| Capability rail already has a current reference path through data and orchestration packs.      | [`openspec/specs/data-platform/spec.md`](../../../openspec/specs/data-platform/spec.md), [`openspec/specs/pipeline-ir/spec.md`](../../../openspec/specs/pipeline-ir/spec.md), [BP-027](bp-027-dual-rail-transition-runtime-closure.md)                   | [`packages/di-effect-data/src/di_effect_data/pipeline/plan/runtime_plans.py`](../../../packages/di-effect-data/src/di_effect_data/pipeline/plan/runtime_plans.py), [`packages/di-effect-orchestration/src/di_effect_orchestration/runtime/compiled/runtime_plans.py`](../../../packages/di-effect-orchestration/src/di_effect_orchestration/runtime/compiled/runtime_plans.py), [`packages/di-effect-orchestration/src/di_effect_orchestration/runtime/projections/runtime_plans.py`](../../../packages/di-effect-orchestration/src/di_effect_orchestration/runtime/projections/runtime_plans.py) |
| Users should start from profiles, packs, modes, proof, and evidence, not package topology.      | [`openspec/specs/kernel/spec.md`](../../../openspec/specs/kernel/spec.md), [BP-027](bp-027-dual-rail-transition-runtime-closure.md)                                                                                                                      | [`packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/catalog.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/catalog.py), [`packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/readiness/projection.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/transition_packs/readiness/projection.py)                                                                                                                                                                                                    |
| External project governance is profile-based and must not assume this repo's topology.          | [`openspec/specs/kernel/spec.md`](../../../openspec/specs/kernel/spec.md), [BP-027](bp-027-dual-rail-transition-runtime-closure.md)                                                                                                                      | [`packages/di-effect-governance/src/di_effect_governance/kernel/external/runtime.py`](../../../packages/di-effect-governance/src/di_effect_governance/kernel/external/runtime.py), [`packages/di-effect-governance/src/di_effect_governance/kernel/external/cli.py`](../../../packages/di-effect-governance/src/di_effect_governance/kernel/external/cli.py)                                                                                                                                                                                                                                      |
| Python 3.12 is the active floor; portability wrappers are retired.                              | [Design-Prep Terminal Absorption](../../planning/design-prep/terminal-absorption.md), [`openspec/specs/data-platform/spec.md`](../../../openspec/specs/data-platform/spec.md), [`openspec/specs/kernel/spec.md`](../../../openspec/specs/kernel/spec.md) | [`.config/tooling/repo/package_metadata.toml`](../../../.config/tooling/repo/package_metadata.toml), [`.config/tooling/repo/python_portability_authority.toml`](../../../.config/tooling/repo/python_portability_authority.toml), [`packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/python_portability)                                                                                                                                                                                                 |
| Next-wave continuation must use bounded capsule, deferred-pack, and coordination refs.          | [`openspec/specs/agent-surface-contracts/spec.md`](../../../openspec/specs/agent-surface-contracts/spec.md), [`openspec/specs/control-plane-coordination/spec.md`](../../../openspec/specs/control-plane-coordination/spec.md)                           | [`packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/execution_capsule.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/execution_capsule.py), [`packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/design_prep/deferred_packs.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/design_prep/deferred_packs.py), [`packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/coordination_status.py`](../../../packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/coordination_status.py)   |

## Terminal Shape

The terminal system has three layers of ownership.

### 1. Shared Substrate

The shared substrate is used by both rails:

| Package group                         | Terminal responsibility                                                                           |
| ------------------------------------- | ------------------------------------------------------------------------------------------------- |
| `di-effect-core`                      | Result, Effect, Computation, injector, scopes, markers, and execution algebra.                    |
| `di-effect-stdlib`                    | Generic utility substrate that is not kernel-semantic.                                            |
| `di-effect-contracts`                 | Provider-neutral declarations, manifests, contracts, IR contracts, evidence, and runtime records. |
| `di-effect-surface` / `di-effect-cli` | Human, agent, CLI, MCP, API, and future UI invocation shells.                                     |
| `di-effect-adapters`                  | Provider-specific backend bindings behind contracts and IR.                                       |
| `di-effect-test`                      | Shared proof fixtures, proof helpers, and acceptance support.                                     |

The current package metadata already encodes this shared/system/capability package role split. The
terminal package names may change only through a governed epoch/topology activation; the semantic
roles must not drift.

### 2. Rail A: System / Governance

Rail A governs repositories, collaboration, policies, proof, continuity, and self-evolution.

Its terminal runtime shape is:

```text
governance profile
  -> subject map
  -> policy/proof/evidence profile
  -> GovernanceIntent
  -> Effect[GovernanceEffectEnv, GovernanceError, GovernancePlan]
  -> TransitionPlan
  -> scanner/advice/mutation/proof/evidence/Chronicle/projection adapters
  -> TransitionOutcome
  -> workcell/capsule
```

The current LTS implementation has:

1. provider-neutral governance intent, subject, plan, outcome, and error contracts;
1. planning as DI+Effect composition;
1. observe/advise runtime envelope;
1. optional adapter invocation with replayable refs;
1. external project profiles; and
1. local filesystem proof/evidence/Chronicle/projection apply closure.

The current LTS implementation does not yet have:

1. mutation-safe scanners as a standard injected capability;
1. repository mutation adapters;
1. rollback adapters;
1. block or auto mode;
1. provider persistence; or
1. complete coordination preflight closure for mutating other worktrees or projects.

### 3. Rail B: Capability

Rail B builds real business and technical capabilities.

Its terminal runtime shape is:

```text
capability declaration
  -> subject spec
  -> contract
  -> semantic IR or artifact envelope
  -> compiled source or execution IR
  -> provider-neutral transition plan
  -> local or provider runtime adapter
  -> evidence bundle
  -> Chronicle-ready event
  -> promotion or evolution transition
```

The current LTS reference path is intentionally concrete:

1. `PipelineSpec` and deterministic graph projection;
1. pipeline/query IR and CAS envelope;
1. `PipelinePlan`;
1. `CompiledOrchestrationSource`;
1. provider projection bundle;
1. transition pack manifest; and
1. local proof/evidence closure.

New capability packs must extend this gold path before inventing a generic framework. Quant/ML
subjects such as dataset, feature, label, model, backtest, signal, portfolio rule, risk rule, and
service boundary must become governed subjects with contracts, artifacts or IR, proof seeds,
evidence refs, and Chronicle facts before any provider UI or backend registry is treated as
authority.

## User Experience Contract

The most usable surface is not a repository-specific operating manual. It is a small command and API
grammar that hides topology until inspection is needed.

The primary current command grammar is:

```text
di-effect repo transition packs
di-effect repo transition readiness --capsule
di-effect repo transition profile-template --pack <pack-id>
di-effect repo transition profile-check --profile <profile.json>
di-effect repo transition plan --profile <profile.json>
di-effect repo transition run --profile <profile.json> --mode observe
di-effect repo transition run --profile <profile.json> --effect-level apply --filesystem-runtime
di-effect repo transition workcell --profile <profile.json> --capsule
```

The primary user concepts are:

1. **Profile**: the project or capability context.
1. **Pack**: the governed capability or governance behavior bundle.
1. **Mode**: `observe` or `advise` in current LTS.
1. **Effect level**: `dry-run`, `advise`, or explicit local `apply`.
1. **Proof**: commands or proof ids that make the transition replayable.
1. **Evidence**: file refs and bundle refs, not embedded log dumps.
1. **Workcell**: compact handoff object for humans and agents.

Advanced concepts such as package owners, adapter wiring, Chronicle payload details, and backend
membranes remain inspectable, but they are not first-contact concepts.

## External Project Governance

The best form for exporting governance to other projects is a **profile and pack product**, not a
copy of this repository's control plane.

The exported shape should be:

1. `ProjectProfile`: roots, repo kind, language or framework hints, and allowed interventions.
1. `SubjectMap`: named governed subjects and owner surfaces in that external project.
1. `PolicyProfile`: selected rules, thresholds, waivers, and escalation policy.
1. `ProofProfile`: proof ids and explicit commands that are safe in that project.
1. `EvidenceSink`: local or remote evidence destination.
1. `GovernancePack`: reusable governance behavior with modes and effect levels.
1. `Workcell`: one compact run outcome that an agent or human can continue from.

The external project does not need to adopt this repo's package layout, OpenSpec tree, DocOS
metadata, or command-plane topology before it can be governed. Those can be optional adapters. The
required boundary is the profile-to-transition contract.

## Quant And Data Platform Support

After the current LTS landing is complete, the governance system can support quant/data-platform
work in two ways:

1. **Governance support**: govern an external quant project through profiles, subject maps, proof
   commands, evidence refs, and workcells.
1. **Capability support**: express quant/data-platform subjects through capability packs that lower
   into pipeline, orchestration, projection, evidence, and Chronicle contracts.

Current LTS support already reaches the first useful boundary: the quant data-platform scenario is a
capability profile over the current data-pipeline pack with local proof/evidence closure. It does
not execute DolphinDB, SeaTunnel, OpenMetadata, OpenLineage, target schedulers, warehouses, model
registries, or provider persistence.

The P312 target evidence from design-prep should be retained as destination design:

1. single semantic center in repo-owned contracts and IR;
1. Temporal as the durable transition executor;
1. Chronicle as judged evidence stream;
1. SeaTunnel as target ingest plane;
1. DolphinDB as target warehouse/SoR plane;
1. OpenMetadata and OpenLineage as metadata/lineage planes;
1. Pants and Dagger as target engineering/proof planes; and
1. role membranes and deletion tests before any backend becomes current support.

None of those target roles should appear as active LTS runtime support until tracked adapters, proof
lanes, and activation gates land.

## Agentic Execution And Token Discipline

Agentic coding support must be a runtime discipline, not a giant prompt.

The terminal agentic model is:

```text
human intent
  -> coordinator resolves subject and slices transition
  -> worker worktrees execute bounded slices
  -> proof/evidence closes each slice
  -> Chronicle records judged facts
  -> workcell/capsule carries only the next needed context
```

Rules:

1. The active coordination carrier is a bounded hotset.
1. Older detail is archived or referenced by Chronicle/evidence refs.
1. The next step is expressed as a capsule, not as a full transcript.
1. Workers receive subject, owner, allowed mutation scope, proof gate, and handoff refs.
1. Repeated failures become earlier checks, templates, or profile validators.
1. Stale worktrees, stale pulses, and dirty peer state are preflight facts before mutation modes can
   be promoted.

This is the mechanism that fixes the previous coordination weakness: the repository must not rely on
one long coordination document or one chat context to carry global state.

## Distance To Terminal State

| Area                       | Current state                                                                                | Terminal gap                                                                                                             |
| -------------------------- | -------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| Kernel semantics           | Tao, Subject, Transition, Chronicle, dual rails, and shared chain are active.                | Keep closing owner splits and residue without adding new metaphysics.                                                    |
| DI+Effect governance       | Planning Effect and injected governance capabilities exist.                                  | Add scanner, advice, mutation, rollback, proof, evidence, Chronicle, and projection adapters as governed capabilities.   |
| Transition runtime         | Catalog, readiness, profile check, plan, run, local apply, workcell, and capsule exist.      | Promote observe/advise adapters, then mutation modes after coordination and rollback gates.                              |
| Capability rail            | Data pipeline, compiled orchestration, and projection packs are current LTS reference packs. | Generalize pack authoring, add quant/ML subject contracts, and add target provider adapters in post-LTS governed slices. |
| External governance        | Profile-backed observe/advise runtime and CLI exist.                                         | Productize templates, examples, proof packs, evidence sinks, and multi-project adoption docs.                            |
| Evidence/Chronicle         | Local evidence bundle and Chronicle-ready event JSON exist.                                  | Decide and implement durable Chronicle persistence and compaction policy for runtime use.                                |
| Agentic coordination       | Bounded workcell/capsule and readiness capsule exist; worktree discipline exists.            | Turn coordinator hotset, stale archival, dirty-peer preflight, and long-run execution into standard proofed runtime.     |
| Current-vs-target boundary | Specs now separate Python 3.12 epoch from P312 target design.                                | Keep target material deferred until activation, then run destructive topology migration.                                 |

## Implementation Roadmap

### Phase 0: Baseline Authority And Quarry Control

Status: complete for the current branch baseline.

Keep:

1. `dev` as coordination and integration root.
1. `task/*` worktrees as mutation slices.
1. the retired `task/kernel-convergence-design-prep` quarry as ledger-backed evidence only.
1. `design-prep-terminal`, `design-prep-slices`, and `design-prep-resolutions` as quarry accounting
   surfaces.

Gate:

1. `openspec list` has no unintended active changes.
1. `di-effect repo task-branch audit-closeout` has no unexpected closeout candidates; the retired
   design-prep quarry must not reappear as a linked implementation worktree.
1. direct mutation happens only in a linked `task/*` worktree.

### Phase 1: Final Architecture Record

Status: this blueprint.

Landing outcome:

1. one active BP records the final dual-rail architecture;
1. current support and target support are separated;
1. every major decision has doc plus code/config evidence; and
1. design-prep is absorbed as quarry evidence, not as an unbounded merge candidate.

Proof:

1. docs validation for this blueprint and the blueprint index;
1. no OpenSpec delta required unless implementation or normative spec changes are made.

### Phase 2: UX Compression And Public Entry Path

Goal: make the current dual-rail surface usable without requiring internal implementation context.

Work:

1. tighten `transition packs`, `readiness`, `profile-template`, `profile-check`, `plan`, `run`, and
   `workcell` docs around the single product model;
1. add examples for governance, external governance, data-pipeline capability, and quant profile;
1. make JSON payloads stable enough for agent and MCP consumption; and
1. keep every payload compact by default with deep refs for inspection.

Proof:

1. CLI snapshot tests for summary and JSON shapes;
1. profile template examples run through profile check, plan, run, and workcell;
1. docs examples use current command names only.

### Phase 3: Adapter-Backed Observe/Advise Runtime

Goal: make governance support operationally useful without mutating targets.

Work:

1. define adapter protocols for scanner, advice producer, proof runner, evidence publisher,
   Chronicle publisher, and projection publisher;
1. keep adapters injected through `GovernanceEffectEnv` or runtime adapter sets;
1. return only bounded refs from adapters;
1. support external projects through local filesystem adapters first; and
1. preserve planning-only behavior when adapters are absent.

Proof:

1. unit tests for adapter success, missing adapter, failing adapter, and ref merging;
1. external project fixture proving observe/advise with evidence refs;
1. workcell and capsule show actual side effects.

### Phase 4: Capability Pack Generalization

Goal: expand capability without bypassing the current data/orchestration gold path.

Work:

1. extract a pack authoring contract for capability packs;
1. make `data-pipeline`, `orchestration-compiled-source`, and `orchestration-projection` the
   examples every new pack must match;
1. add subject contract templates for dataset, feature, model, signal, service, and quality check;
1. lower each new subject to repo-owned artifact or IR before any provider projection; and
1. attach proof ids and evidence sink refs at the pack boundary.

Proof:

1. pack catalog and readiness include authoring contracts;
1. new pack fixture compiles to a provider-neutral transition plan;
1. provider-specific target names remain downstream boundaries unless implemented.

### Phase 5: Evidence And Chronicle Promotion

Goal: make evidence and Chronicle usable as durable memory, not only JSON by-products.

Work:

1. stabilize evidence bundle schemas and Chronicle-ready event schemas;
1. decide the current-LTS Chronicle persistence adapter boundary;
1. keep generated reports and dashboards as projections;
1. add replay and compaction commands that start from evidence refs; and
1. make failed runs first-class Chronicle facts.

Proof:

1. schema tests for evidence and Chronicle payloads;
1. replay test from workcell evidence refs;
1. projection regeneration test from canonical records.

### Phase 6: Coordination Preflight And Mutation Gate

Goal: make mutation possible without making it unsafe.

Work:

1. bound active coordination carriers and archive stale detail;
1. implement stale pulse and dirty peer worktree preflight as hard facts;
1. define allowed interventions per profile;
1. add mutation-disabled enforcement to run envelopes;
1. design rollback evidence and apply/undo semantics; and
1. only then add mutation adapters.

Proof:

1. mutation preflight tests for dirty peers, stale carriers, missing rollback, and disabled profile;
1. block and auto modes remain unsupported until all preflight gates pass;
1. no mutation executes in current observe/advise paths.

### Phase 7: Long-Run Agentic Coordinator

Goal: turn long-running agentic execution from chat behavior into repository behavior.

Work:

1. define a coordinator state capsule with next action, active slices, blocked slices, and proof
   gates;
1. give every slice an owner subject, worktree, evidence refs, and closeout rule;
1. emit liveness and progress during long proof lanes;
1. make completed slices shrink the active hotset automatically; and
1. archive old detail instead of carrying it in prompts.

Proof:

1. coordinator capsule stays bounded under repeated updates;
1. long-running proof emits liveness;
1. closeout removes completed active state but preserves Chronicle/evidence refs.

### Phase 8: External Governance Productization

Goal: make governance of other projects a supported use case.

Work:

1. provide project profile templates for common repo kinds;
1. provide proof profile templates and evidence sink templates;
1. add an external governance quickstart and reference examples;
1. support local filesystem proof/evidence first;
1. add MCP and Python API entrypoints over the same profile/run/workcell surfaces; and
1. keep target project topology adapter-based.

Proof:

1. external fixture can be copied into a temp project and governed in observe/advise;
1. JSON workcell contains subject ids, proof ids, evidence refs, and unsupported mutation flags;
1. docs never require adoption of this repo's package topology.

### Phase 9: Quant/ML Capability Expansion

Goal: support real quant/data-platform capability work while preserving current-vs-target honesty.

Work:

1. add quant/ML subject contracts on top of current pipeline and metadata semantics;
1. represent datasets, PIT products, features, labels, models, backtests, signals, risk rules, and
   services as governed subjects;
1. require reproducibility commands and promotion evidence;
1. add local fixtures before target engines;
1. add provider membranes for DolphinDB, SeaTunnel, OpenMetadata, and OpenLineage only when tracked
   adapters and proof exist.

Proof:

1. current LTS fixtures prove local planning plus local evidence closure;
1. target backend adapters stay absent from current readiness until implemented;
1. promotion transitions require evidence refs rather than notebook or dashboard status alone.

### Phase 10: P312 And Target Topology Activation

Goal: execute the destructive target migration only after the current LTS line is closed.

Work:

1. open an explicit Python-floor activation change;
1. move P312-only syntax, package repartition, Pants, Dagger, SeaTunnel, DolphinDB, OpenMetadata,
   and other target roles behind governed slices;
1. preserve the kernel chain and profile/pack/workcell experience;
1. keep the retired `di-effect-foundation` namespace absent from active package and example
   surfaces; and
1. run role membrane and deletion tests for every selected backend.

Proof:

1. Python-floor gate passes in CI;
1. package metadata and root topology update through one normative change;
1. current LTS transition examples are either preserved or replaced by proven P312 equivalents.

## OpenSpec Policy

This blueprint can land as design documentation because it does not change executable behavior or
live normative spec text.

OpenSpec is required for any follow-up that:

1. changes runtime behavior;
1. adds or changes public CLI/API/MCP contracts;
1. promotes a target backend to current support;
1. changes capability pack contracts;
1. adds mutation, block, auto, rollback, or provider execution behavior; or
1. changes current-vs-target support claims in specs.

## Non-Negotiable Invariants

1. Do not split governance and capability into separate kernels.
1. Do not make providers, dashboards, notebooks, or external portals semantic owners.
1. Do not claim P312 or target backend support on the current LTS line without code and proof.
1. Do not make mutation support a UX toggle before coordination and rollback preflight close.
1. Do not copy design-prep files into `dev`; mine them through bounded slices.
1. Do not expand user mental load as features grow; add profiles, packs, templates, workcells, and
   capsules instead.
1. Do not preserve wrapper-only surfaces as compatibility theater.

The terminal system is powerful because it is narrower than the current mixed repo: one kernel, two
rails, shared contracts, injected capabilities, compact evidence, and explicit evolution.
