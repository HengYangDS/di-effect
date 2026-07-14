# Proposal: transition-kernel-terminal-design

---

## Why

`kernel-convergence` has landed into `dev`, but the repository still needs one current-base terminal
design that is explicit about three facts:

1. the current implementation is still a pre-floor Python-compatible LTS line;
1. `task/target-design-extraction corpus` is valuable target-design evidence, not a merge unit;
1. the product is a capability plus governance system, not a governance-only control plane.

Without this design, future work will keep rediscovering the same ambiguities:

- whether `di-effect-core`, `di-effect-contracts`, `di-effect-governance`, `di-effect-data`,
  `di-effect-orchestration`, `di-effect-tooling`, and `di-effect-cli` are peers or shells around one
  smaller kernel;
- whether agentic coding should be represented as more prompt context, more worktree rules, or a
  first-class transition coordination model;
- whether external project governance and quant/ML capability delivery are separate products or two
  profiles over one transition substrate;
- whether P312 target architecture may be implemented before the active landing line is frozen;
- how to reduce token, context, proof, and closeout cost without reducing capability or correctness.

This change records the terminal design and landing route while staying honest about current code
reality. It also lands the first LTS-compatible transition runtime contract slice. It does not claim
the full runtime already exists.

---

## What Changes

In scope:

- record a fact-grounded terminal design for the shared transition kernel;
- define the current LTS posture and the follow-up destructive P312 posture without mixing the two;
- define the dual-rail end state: system/governance rail plus capability rail over one substrate;
- define agentic programming as governed transition coordination, not as a separate semantic rail;
- define the low-cognitive-load public model: `Declare -> Compile -> Run -> Prove -> Evolve`;
- define current and terminal package ownership, including what `di-effect-core` and adjacent
  packages should become;
- define the object model for intent, subject, contract, artifact, plan, effect, backend, evidence,
  memory, and evolution;
- define token-economical agent capsules and proof selection as first-class design requirements;
- define the quant/ML platform as the first capability proof, not as a separate data-platform stack;
- define a landing route with gates, proof obligations, worktree handling, and expected work size;
- add provider-neutral LTS contract objects for transition artifacts, plans, runs, evidence bundles,
  and Chronicle-ready outcomes;
- add provider-neutral profile and pack manifest contracts as the low-cognitive-load runtime context
  boundary;
- add a governance planning-to-runtime bridge that lowers `GovernancePlan` into the shared
  `TransitionPlan` contract for future observe/advise runtime work;
- add a capability planning-to-runtime bridge that lowers compiled `PipelinePlan` objects and their
  IR/CAS artifacts into the shared `TransitionPlan` contract;
- add a compiled-orchestration-source planning-to-runtime bridge so capability lowering can continue
  through the current orchestration compilation path before adapter projection;
- add a governance observe/advise planning runtime envelope that returns transition runs, evidence,
  and Chronicle-ready outcomes without claiming mutation, proof execution, or persistence;
- add an optional governance observe/advise runtime adapter boundary for injected scanner,
  proof-runner, evidence-publisher, Chronicle-publisher, and projection-publisher implementations
  that return refs without adding built-in mutation, rollback, or provider persistence;
- add a local filesystem adapter family for bounded state snapshots, explicit proof command results,
  `EvidenceBundle` JSON, Chronicle-ready event JSON, and compact projection JSON only when
  explicitly injected into the observe/advise runtime;
- extend governance and data runtime-plan bridges so profiles and pack manifests can resolve mode,
  proof, pack, profile, and metadata context;
- add external project governance profile contracts for project shape, subject maps, policy, proof,
  evidence sinks, and transition-profile projection without scanning or mutating other projects;
- add an external project governance observe/advise runtime bridge that turns external profiles into
  governance intents, subject resolution, runtime profiles, optional runtime adapters, and planning
  outcomes;
- add an orchestration projection-bundle bridge so adapter projections remain transition artifacts
  after compiled-source lowering and before provider execution;
- extend transition pack manifests and current capability pack builders so data pipeline,
  compiled-orchestration, and orchestration-projection plans preserve evidence sink refs as pack
  context without implying provider execution or evidence writing;
- connect external project governance runtime to the command-plane CLI through
  `repo governance external-run`, including explicit filesystem runtime adapters for local
  non-`di-effect` project fixtures;
- add delta requirements for kernel, agent surfaces, control-plane coordination, data-platform, and
  pipeline IR.

Out of scope:

- implementing the full governance runtime in this change;
- physically repartitioning packages on the current runtime line branch;
- promoting Python `>=3.12` or P312-only tools into current implementation truth;
- merging the dirty `task/target-design-extraction corpus` worktree wholesale;
- closing or deleting retained worktrees without operator approval;
- running real Chronicle compaction while dirty peer worktrees remain present;
- recreating root `scripts/` as implementation shortcuts.

---

## Capabilities

### New Capabilities

None. The terminal design extends existing kernel, agent, coordination, data, and IR capabilities.

### Modified Capabilities

- `kernel`: subject=universal-transition-kernel; reuse=extend; change=the active kernel must define
  the terminal system as one transition substrate with governance and capability rails as profiles,
  not separate semantic kernels; facet:lifecycle=authoring,implementation,runtime,validation;
  facet:surface=docs,schema
- `agent-surface-contracts`: subject=agentic-transition-coordination; reuse=extend; change=agentic
  programming must operate through intent frames, subject resolution, role plans, handoff packets,
  evidence bundles, and Chronicle facts instead of relying on long prompt memory or hidden provider
  state; facet:lifecycle=authoring,runtime,validation; facet:surface=cli,mcp,docs
- `control-plane-coordination`: subject=coordinator-and-capsule-runtime; reuse=extend;
  change=coordination must expose one coordinator role, bounded task/capsule state, dirty-peer
  preflight, and reclaimable handoff semantics before mutation-capable governance is promoted;
  facet:lifecycle=runtime,validation; facet:surface=cli,docs,schema
- `data-platform`: subject=quant-ml-capability-transition-pack; reuse=extend; change=quant and ML
  capability support must be modeled as governed subjects, contracts, transitions, evidence, and
  Chronicle facts over the same kernel rather than as a vendor-specific data stack;
  facet:lifecycle=authoring,runtime,validation; facet:surface=docs,cli
- `pipeline-ir`: subject=capability-lowering-and-proof-spine; reuse=extend; change=capability
  execution must lower declarations into artifacts, IR, compiled sources, backend bindings, and
  evidence while preserving backend replacement and proof selection; facet:lifecycle=implementation,
  runtime,validation; facet:surface=docs,cli

---

## Impact

- Affected design artifacts:

  - `openspec/changes/transition-kernel-terminal-design/design.md`
  - `openspec/changes/transition-kernel-terminal-design/tasks.md`
  - `openspec/changes/transition-kernel-terminal-design/specs/kernel/spec.md`
  - `openspec/changes/transition-kernel-terminal-design/specs/agent-surface-contracts/spec.md`
  - `openspec/changes/transition-kernel-terminal-design/specs/control-plane-coordination/spec.md`
  - `openspec/changes/transition-kernel-terminal-design/specs/data-platform/spec.md`
  - `openspec/changes/transition-kernel-terminal-design/specs/pipeline-ir/spec.md`

- Affected code/tests:

  - `packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/__init__.py`
  - `packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/artifacts.py`
  - Path:

    ```text
    packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/context/__init__.py
    ```

  - Path:

    ```text
    packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/context/profiles.py
    ```

  - `packages/di-effect-contracts/src/di_effect_contracts/repo/governance/external/__init__.py`
  - `packages/di-effect-contracts/src/di_effect_contracts/repo/governance/external/composition.py`
  - `packages/di-effect-contracts/src/di_effect_contracts/repo/governance/external/evidence.py`
  - `packages/di-effect-contracts/src/di_effect_contracts/repo/governance/external/policy.py`
  - `packages/di-effect-contracts/src/di_effect_contracts/repo/governance/external/project.py`
  - `packages/di-effect-contracts/src/di_effect_contracts/repo/governance/external/proof.py`
  - `packages/di-effect-contracts/src/di_effect_contracts/repo/governance/external/subjects.py`
  - `packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/evidence.py`
  - `packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/fields.py`
  - `packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/normalization.py`
  - `packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/outcomes.py`
  - `packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/plans.py`
  - `packages/di-effect-contracts/src/di_effect_contracts/repo/transitions/runtime/runs.py`
  - `packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/catalog.json`
  - `packages/di-effect-data/src/di_effect_data/pipeline/plan/runtime_plans.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/adapters/__init__.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/adapters/filesystem/__init__.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/adapters/filesystem/chronicle.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/adapters/filesystem/evidence.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/adapters/filesystem/io.py`
  - Path:

    ```text
    packages/di-effect-governance/src/di_effect_governance/kernel/adapters/filesystem/projection.py
    ```

  - `packages/di-effect-governance/src/di_effect_governance/kernel/adapters/filesystem/proof.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/adapters/filesystem/state.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/adapters/runtime.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/external/__init__.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/external/cli.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/external/runtime.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/runtime.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/runtime_plans.py`
  - `packages/di-effect-orchestration/src/di_effect_orchestration/runtime/compiled/runtime_plans.py`
  - `packages/di-effect-orchestration/src/di_effect_orchestration/runtime/projections/__init__.py`
  - Path:

    ```text
    packages/di-effect-orchestration/src/di_effect_orchestration/runtime/projections/runtime_plans.py
    ```

  - `tests/unit/di_effect_contracts/test_external_governance_profiles.py`
  - `tests/unit/di_effect_data/pipeline/plan/test_pipeline_runtime_plans.py`
  - `tests/unit/di_effect_contracts/test_transition_runtime_contracts.py`
  - `tests/unit/di_effect_governance/test_kernel_runtime_plans.py`
  - `tests/unit/di_effect_orchestration/test_compiled_runtime_plans.py`
  - `tests/unit/di_effect_governance/test_external_runtime.py`
  - `tests/unit/di_effect_governance/test_external_cli.py`
  - `tests/unit/di_effect_governance/test_runtime_filesystem_adapters.py`
  - `tests/unit/di_effect_cli/test_repo_commands.py`
  - `tests/unit/di_effect_orchestration/test_projection_runtime_plans.py`

- Current documentation evidence used:

  - `system/tao.md`
  - `docs/adr/accepted/adr-032-python-portability-boundary.md`
  - `docs/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md`
  - `docs/operations/blueprint/bp-023-subject-transition-kernel-blueprint.md`
  - `docs/operations/blueprint/bp-026-tao-system-full-landing-plan.md`
  - `docs/operations/blueprint/bp-032-convergence-velocity-and-close-first-execution-protocol.md`
  - `openspec/changes/land-dual-rail-governance-capability-runtime/design.md`
  - `openspec/changes/fix-coordination-carriers-and-preflight/design.md`

- Current code evidence used:

  - `packages/di-effect-core/src/di_effect_core/runtime/effect.py`
  - `packages/di-effect-core/src/di_effect_core/computation/core.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/effects.py`
  - `packages/di-effect-contracts/src/di_effect_contracts/repo/governance/kernel/`
  - `packages/di-effect-data/src/di_effect_data/pipeline/spec/core.py`
  - `packages/di-effect-data/src/di_effect_data/pipeline/plan/compiler.py`
  - `packages/di-effect-data/src/di_effect_data/ir/execution/emit.py`
  - `packages/di-effect-orchestration/src/di_effect_orchestration/runtime/compilation.py`

- Interfaces, migrations, or operational risks:

  - This change raises the bar for evidence-backed design and implements only the planning runtime
    plus an explicit optional ref adapter boundary and local filesystem-backed observe/advise
    adapters; it still does not include mutation adapters, rollback, block mode, or auto mode.
  - Current governance support must continue to be described as planning-first until execution,
    proof, Chronicle persistence, and projection have default governed implementations rather than
    injected adapters.
  - The destructive terminal package topology must not be implemented on the current runtime line
    branch.
  - Dirty peer worktrees remain a hard operational constraint for real shared-state mutation.
