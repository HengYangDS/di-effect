# Proposal: unify-external-orchestrator-compilation

---

## Why

The repository already states the right boundary in ADR and OpenSpec: Airflow 3, Dagster, Prefect,
and DolphinScheduler are optional external orchestrator adapters, not co-equal kernel runtime
owners. The code does not actually honor that boundary yet. Adapter exports still behave like
shallow metadata renames, while Dagster and Prefect tool surfaces bypass the adapters and hand-build
provider-native shells that drift away from the canonical `PipelineSpec` semantics.

That split makes the repository look like it "supports" four orchestrators while still failing to
model their actual control-plane primitives: Airflow authoring and asset-aware schedules, Dagster
asset/job/schedule composition, Prefect flow plus deployment/work-pool semantics, and
DolphinScheduler workflow-definition payloads. The branch needs one explicit change that forces all
four projections through one canonical orchestration compilation plan before any platform-native
artifact is emitted.

---

## What Changes

In scope:

- introduce one canonical orchestration compilation plan between `PipelineSpec` graph projection and
  Airflow, Dagster, Prefect, and DolphinScheduler exports
- expose one public compiled runtime surface (`CompiledAssetBinding`,
  `CompiledOrchestrationTrigger`, `CompiledOrchestrationTask`, `CompiledOrchestrationPlan`,
  `CompiledOrchestrationSource`) so adapter-facing semantics do not hide behind private plan models
- move schedule, event trigger, lineage/asset binding, governance metadata, runtime-context
  normalization, and policy resolution into that shared compilation layer instead of re-deriving
  them inside each adapter or tool surface
- add one compile-once/project-many bundle helper for entrypoints that need multiple provider
  projections from the same business pipeline
- split broader quant data-platform ecosystem bridges by integration mechanism and semantic owner,
  including stream/reactive, governance/catalog/lineage, data-quality/transform, observability,
  AI/MCP, tool-stack services, and CLI plugins
- extend adapters so they can emit richer platform-native artifacts from the shared plan, including
  canonical tool-facing exports for Airflow DAGs, Dagster jobs or definitions, Prefect flows or
  deployment payloads, and DolphinScheduler process-definition payloads
- converge tracked tool surfaces on explicit precompile plus canonical adapter projection instead of
  keeping repo-local graph or flow builders that bypass the adapter contract
- tighten repo governance so `build_export_payload()` remains adapter-internal and package-internal
  dependency directions stay explicit
- update OpenSpec, ADR-035, guides, and tests so the contract and implementation match

Out of scope:

- making any external orchestrator part of the default repo-kernel durable runtime
- building hosted event listeners, production automations, or remote deployment control planes for
  every provider in this change
- redefining the `PipelineSpec` DSL, policy registry, or Temporal-first kernel runtime boundary

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pipeline-ir`: subject=external-orchestrator-compilation; reuse=extend; change=adapter-facing
  pipeline projections must compile once into a canonical orchestration plan that resolves
  deterministic graph order, trigger semantics, lineage or asset bindings, governance metadata,
  runtime context, and compiled provider-policy facets before Airflow, Dagster, Prefect, or
  DolphinScheduler projections are emitted or consumed by tool surfaces; projection bundles consume
  that explicit precompiled source rather than compiling on behalf of callers;
  facet:lifecycle=runtime,validation; facet:surface=cli,docs
- `provider-boundaries`: subject=data-platform-ecosystem-integration-mechanisms; reuse=extend;
  change=quant data-platform ecosystem integrations must be classified by mechanism and semantic
  owner, with optional SDK facts owned by package-local registries and projected into pyproject
  extras, generated requirement groups, plugin manifests, MCP profiles, and tool-stack services
  without duplicating version or capability facts in docs or provider-specific wrappers;
  facet:lifecycle=runtime,validation; facet:surface=cli,docs

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `packages/di-effect-orchestration/src/di_effect_orchestration/contracts/adapters.py`
  - `packages/di-effect-orchestration/src/di_effect_orchestration/runtime/compiled/*.py`
  - Path:

    ```text
    packages/di-effect-orchestration/src/di_effect_orchestration/runtime/providers/*.py
    ```

  - Path:

    ```text
    packages/di-effect-orchestration/src/di_effect_orchestration/runtime/integrations/*.py
    ```

  - `packages/di-effect-governance/src/di_effect_governance/runtime/integrations/*.py`
  - `packages/di-effect-data/src/di_effect_data/quality/integrations/*.py`
  - Path:

    ```text
    packages/di-effect-observability/src/di_effect_observability/runtime/integrations/*.py
    ```

  - `packages/di-effect-ai/src/di_effect_ai/providers/*.py`
  - `packages/di-effect-core/src/di_effect_core/hooks/plugins.py`
  - `packages/di-effect-cli/src/di_effect_cli/doctor/extensions/scaffold.py`
  - Path:

    ```text
    packages/di-effect-orchestration/src/di_effect_orchestration/runtime/projection_bundle.py
    ```

  - `packages/di-effect-orchestration/src/di_effect_orchestration/runtime/export.py`
  - `packages/di-effect-orchestration/src/di_effect_orchestration/platforms/airflow.py`
  - `packages/di-effect-orchestration/src/di_effect_orchestration/platforms/dagster.py`
  - `packages/di-effect-orchestration/src/di_effect_orchestration/platforms/prefect.py`
  - Path:

    ```text
    packages/di-effect-orchestration/src/di_effect_orchestration/platforms/dolphinscheduler.py
    ```

  - `.config/tooling/repo/module_dependency_contracts.toml`
  - `di_effect_tooling.tools.airflow.workflows.*`
  - `di_effect_tooling.tools.dagster.workflows.repository`
  - `di_effect_tooling.tools.prefect.workflows.quant_daily.flow`
  - `di_effect_tooling.tools.dolphinscheduler.workflows.*`
  - `tests/unit/di_effect_orchestration/*.py`
  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/contracts/test_module_dependency_contracts_orchestration.py
    ```

  - `docs/adr/accepted/adr-035-orchestration-adapter-contract.md`
  - `docs/guides/data-platform/adapters.md`
  - `docs/guides/data-platform/ecosystem-integration-mechanisms.md`
  - `openspec/changes/unify-external-orchestrator-compilation/specs/pipeline-ir/spec.md`
  - Path:

    ```text
    openspec/changes/unify-external-orchestrator-compilation/specs/provider-boundaries/spec.md
    ```

- Interfaces, migrations, or operational risks:

  - adapter export payloads gain a richer shared compilation model and some adapters gain new export
    formats, so focused contract tests and tool-surface wiring must move together
  - tool stacks remain optional proof lanes, but their tracked repo surfaces now depend on explicit
    precompiled sources plus canonical adapter exports instead of script-local graph assembly
  - package-internal dependency directions inside `di-effect-orchestration` become tracked policy
    rather than convention only
  - destructive refactor is allowed for the adapter internals, but the kernel boundary stays fixed:
    Temporal remains the repo-runtime durable executor and external orchestrators remain optional
    capability surfaces only
