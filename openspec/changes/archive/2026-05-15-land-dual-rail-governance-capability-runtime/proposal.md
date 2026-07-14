# Proposal: land-dual-rail-governance-capability-runtime

---

## Why

The repository has reached the point where the old `kernel-convergence` work has landed on `dev`,
but the design truth still needs one current-base, current-runtime-compatible landing contract.
Without that contract, the next implementation steps can conflate three different states:

1. current `dev` implementation reality,
1. future extraction corpus target material, and
1. the planned Python `>=3.12` modernization program.

That blur is already visible in the repo. The current kernel documents describe one kernel and two
rails, while current code shows a stronger capability rail than governance execution rail. The
governance package has a DI+Effect planning kernel, but mutation, proof execution, Chronicle
persistence, and projection publishing are still adapter/runtime work. The data and orchestration
packages already have a stronger capability path through `PipelineSpec`, IR emission, CAS artifacts,
compiled orchestration sources, and adapters.

The archived extraction worktree contains useful target discipline: truth classes, epoch gates,
current vs target gap registers, and selected data-platform target architecture. It also contains
material that must not be absorbed directly into the current current runtime line branch: Python
3.12-only tooling choices, root `scripts` checks, large package repartition plans, and target tool
centers that are not current repo facts.

This change creates the fact-grounded bridge: one dual-rail end-state design and implementation
roadmap that is backed by both current documentation evidence and current code evidence.

---

## What Changes

In scope:

- record the current fact boundary for `dev`, the `task/target-design-extraction corpus` worktree,
  active OpenSpec state, current runtime line, and current package/code reality
- define the current-runtime-compatible end-state as a DI+Effect capability and governance fabric,
  not a governance-only system
- bind the system/governance rail and capability rail to the same chain:
  `subject/capability -> contract -> IR -> Effect/Computation -> runtime plan -> adapter -> outcome
  -> evidence -> Chronicle -> evolve`
- make the current governance gap explicit: the package has a planning Effect kernel, not a full
  transition runtime
- make the current capability strength explicit: data/orchestration already form the reference
  capability path
- define the low-cognitive-load experience boundary: users see profiles, packs, declared specs,
  explicit run modes, proof, and evidence; internal package topology stays behind the command/API
  surface
- record the coordination precondition for mutation-capable governance runtime: bounded carriers,
  stale-presence archival, mutation-disabled projection, dirty-peer preflight, and safe Chronicle
  compaction must be closed before block/auto behavior is promoted
- absorb only the extraction corpus material that is compatible with the current epoch: truth-class
  discipline, epoch/gate discipline, gap-register discipline, and target-doc checking as a
  package-owned command-plane idea
- reject direct absorption of P312-only stack choices, root `scripts`, dirty worktree wholesale
  merge, or package renames while the current runtime line epoch is active
- define the implementation sequence from evidence ledger through governance runtime, capability
  pack unification, external project profiles, and planned P312 activation

Out of scope for this change:

- implementing the full governance runtime in one patch
- promoting Python `>=3.12` target architecture to current repo fact
- landing SeaTunnel, OpenMetadata, Pants, Dagger, msgspec, Cyclopts, basedpyright, or other
  P312-target choices on the current current runtime line branch
- recreating root `scripts/` or adding executable aliases outside the `di-effect` command plane
- merging the dirty archived extraction worktree wholesale

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=dual-rail-governance-capability-fabric; reuse=extend; change=the active kernel
  must define the current-runtime-compatible end state as one DI+Effect fabric with a
  system/governance rail and a capability rail sharing the same contract, IR, Effect, runtime,
  evidence, and Chronicle substrate; facet:lifecycle=authoring,implementation,validation;
  facet:surface=docs,cli
- `kernel`: subject=profile-pack-experience-boundary; reuse=extend; change=dual-rail governance and
  capability outputs must present profiles, packs, run modes, proof, and evidence as the public
  experience boundary rather than requiring users to learn package topology or carrier internals;
  facet:lifecycle=authoring,runtime,validation; facet:surface=docs,cli,schema
- `data-platform`: subject=capability-rail-current-vs-target-gap-register; reuse=extend;
  change=data-platform and quant-platform support claims must separate current implementation
  reality from selected target design and must lower through the current current-runtime-compatible
  capability spine before any vendor runtime or portal is treated as supported;
  facet:lifecycle=authoring, validation; facet:surface=docs
- `pipeline-ir`: subject=capability-compiler-lowering-spine; reuse=extend; change=the capability
  rail must treat `PipelineSpec`, pipeline/query IR, CAS envelopes, compiled orchestration sources,
  and adapters as the current reference lowering path for capability execution while keeping vendor
  runtimes downstream; facet:lifecycle=runtime,validation; facet:surface=docs,cli

If direct runtime implementation follows this work, split follow-up changes by the runtime slice
being landed: governance planning-to-execution, Chronicle persistence, proof runner adapter,
capability pack registry, external project profiles, or P312 modernization gate.

---

## Impact

- Affected design and change artifacts:

  - `openspec/changes/land-dual-rail-governance-capability-runtime/design.md`
  - `openspec/changes/land-dual-rail-governance-capability-runtime/tasks.md`
  - `openspec/changes/land-dual-rail-governance-capability-runtime/specs/kernel/spec.md`
  - `openspec/changes/land-dual-rail-governance-capability-runtime/specs/data-platform/spec.md`
  - `openspec/changes/land-dual-rail-governance-capability-runtime/specs/pipeline-ir/spec.md`

- Code evidence used by the design:

  - `packages/di-effect-core/src/di_effect_core/runtime/effect.py`
  - `packages/di-effect-core/src/di_effect_core/computation/core.py`
  - `packages/di-effect-core/src/di_effect_core/injector/variants/core.py`
  - `packages/di-effect-contracts/src/di_effect_contracts/repo/governance/kernel/*.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/effects.py`
  - `packages/di-effect-data/src/di_effect_data/pipeline/spec/core.py`
  - `packages/di-effect-data/src/di_effect_data/ir/execution/emit.py`
  - `packages/di-effect-data/src/di_effect_data/pipeline/plan/compiler.py`
  - `packages/di-effect-orchestration/src/di_effect_orchestration/runtime/compilation.py`
  - `packages/di-effect-orchestration/src/di_effect_orchestration/contracts/adapters.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/portability/runtime-floor.py
    ```

  - `packages/removed runtime package/src/removed_runtime_namespace/runtime/attrs.py`

- Interfaces, migrations, or operational risks:

  - This change is intentionally design-first. It should not claim runtime completeness before code
    exists.
  - The current design exposes a real mismatch between ADR-003 and the existing
    `di_effect_core.computation.io/reader/state/writer` modules. Follow-up work must either remove
    or relocate those modules through a governed change; new code must not expand that mismatch.
  - The planned P312 target can be recorded as target design only. Current implementation choices
    must remain current-runtime-compatible until the epoch gate changes.
