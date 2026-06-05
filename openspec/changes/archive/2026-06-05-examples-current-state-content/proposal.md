# Proposal: examples-current-state-content

---

## Why

The examples topology now uses semantic roots, but the content still reads too much like a directory
catalog. That hides the current repository reality: data-platform examples are the first current LTS
capability proof surface, and support claims must route through repo-owned pipeline semantics,
transition packs, compiled orchestration sources, projection bundles, and local evidence refs before
any provider or target backend is treated as current support.

The examples docs should answer two questions directly:

- Which governed subject owns this example?
- What current support boundary or proof command makes the example true?

They should not imply that solution layers, production stages, provider schedulers, target data
engines, metadata portals, or runtime artifact buckets are current example owners.

---

## What Changes

In scope:

- Rewrite the examples root README as a current proof-surface map instead of only a directory
  contract.
- Add current LTS support lookup and command references for transition packs, capability readiness,
  golden-path workflow, quant profile templates, and the external governance fixture.
- Rewrite `examples/data_platform/README.md` around the current lowering chain: `PipelineSpec`,
  IR/CAS, `PipelinePlan`, `CompiledOrchestrationSource`, projection bundles, transition plans or
  profiles, and local evidence refs.
- Tighten leaf README content for quant, governance, orchestration, and hot-path examples so each
  leaf states its current role and downstream provider boundary.
- Remove obsolete public docstring wording, builder names, payload keys, test stories, and owner
  metadata such as solution-layer, PoC, generic platform, and stage-number descriptions where they
  make public example entrypoints misrepresent their current role.
- Update pipeline DSL examples to current `Param[...]`, `compile_pipeline(...)`, and
  `run_pipeline_locally(...)` usage, and fix local plan-runner override filtering exposed by those
  examples.
- Update the orchestration projection guard so it checks real projection-facing docs and examples.

Out of scope:

- Moving example files or changing the accepted top-level examples topology.
- Adding provider execution, provider persistence, mutation, rollback, target backend support, or
  compatibility wrappers for old example paths.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `repo-ontology-governance`: subject=examples-current-state-content; reuse=extend; change=examples
  navigation and README surfaces describe current proof and support boundaries while preserving
  semantic roots and excluding private helper/runtime-state ownership;
  facet:lifecycle=implementation,validation; facet:surface=docs,schema; facet:consumer=human,agent;
  facet:authority=repo-local
- `data-platform`: subject=data-platform-example-current-state; reuse=extend; change=data-platform
  examples present current-LTS capability-pack support, lowering boundaries, external governance
  fixture evidence, and downstream provider/target limits without claiming unimplemented runtime
  support; facet:lifecycle=implementation,validation; facet:surface=docs,schema;
  facet:consumer=human,agent; facet:support_status=current-lts; facet:authority=repo-local

---

## Impact

- Affected docs:

  - `examples/README.md`
  - `examples/index.md`
  - `examples/reference.md`
  - `examples/data_platform/README.md`
  - selected `examples/data_platform/*/README.md` leaf docs

- Affected code/tests:

  - Public example module docstrings and builder names that still described obsolete solution, PoC,
    or stage posture.
  - Data-platform example payloads that exposed `stage` instead of a semantic `example_subject`.
  - DataHub example runner behavior that implied direct portal emission rather than local payload
    evidence.
  - Example ownership and test labels that overclaimed platform ownership instead of concrete
    `data-platform` or `quant-research` responsibility.
  - `di_effect_data.pipeline.plan.runner` local override filtering for multi-step `Param[...]`
    examples.
  - `tests/unit/examples/test_orchestration_projection_surfaces.py`
  - `tests/unit/di_effect_data/pipeline/plan/test_pipeline_plan_execution.py`

- Affected specs:

  - `openspec/specs/repo-ontology-governance/spec.md`
  - `openspec/specs/data-platform/spec.md`

- Interfaces, migrations, or operational risks:

  - No example module path changes.
  - No command behavior changes.
  - No new provider or target backend support is claimed.
