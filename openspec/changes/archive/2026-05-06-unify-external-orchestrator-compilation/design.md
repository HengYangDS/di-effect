# Design: unify-external-orchestrator-compilation

---

## Context

The repository already knows, normatively, that external orchestrators are adapter projections over
`PipelineSpec` rather than kernel runtime owners. Before this change, the implementation did not
reflect that model. `build_export_payload()` behaved like a flattened mapping helper, compiled
semantics hid behind private plan models, and tracked tool surfaces constructed provider artifacts
without an explicit compile boundary.

That drift creates two classes of problems at once. First, the code underuses the frameworks:
Airflow 3 authoring, Dagster asset or job composition, Prefect flow and deployment semantics, and
DolphinScheduler workflow definition payloads are modeled too shallowly. Second, the repository has
no single place where adapter-facing semantics are compiled and judged, so every platform surface is
free to drift on schedule, trigger, lineage, context, and policy behavior.

---

## Goals / Non-Goals

**Goals:**

- introduce one canonical orchestration compilation plan for external orchestrator adapters
- compile trigger, lineage, governance, runtime-context, and task-policy semantics once and reuse
  them across all platform projections
- let adapters emit richer provider-native artifacts while keeping exports deterministic and
  optional-dependency-safe
- retire tool-local graph or flow assembly where the canonical adapter can own the projection
- keep the worker-runtime seam separate from external orchestrator exports

**Non-Goals:**

- promote Airflow, Dagster, Prefect, or DolphinScheduler into repo-kernel runtime ownership
- implement fully managed hosted sensors, automations, or deployment registries for every provider
- move `PipelineSpec` validation or policy ownership out of `di-effect-data`
- add compatibility wrappers that preserve the shallow architecture under new names

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change`
  - the live `openspec/specs/pipeline-ir/spec.md` owner surface
  - the existing `kernel` and `runtime-readiness` live specs as neighboring boundary authority

- Repo-local extensions retained:

  - tracked optional tool stacks under `tools/airflow`, `tools/dagster`, `tools/prefect`, and
    `tools/dolphinscheduler`
  - example-specific task factories or step runners where a provider needs repo-local execution
    wiring beyond the canonical compilation plan
  - repository-local validation gates, pytest contract suites, and docs mirrors that prove the
    compilation model is actually being used

- Rejected parallel workflow:

  - separate per-provider mini-contracts or tool-local graph builders, because that keeps Airflow,
    Dagster, Prefect, and DolphinScheduler as four drifting semantic owners instead of one adapter
    family over the same pipeline projection boundary

---

## Decisions

- Extend `pipeline-ir` rather than introducing a new capability. The stable owner object is still
  the adapter-facing pipeline projection layer, not proof-lane composition or runtime readiness.
- Add a canonical orchestration compilation plan between `PipelineSpec` and platform exporters. That
  plan owns deterministic order, edges, roots, trigger classification, lineage bindings, governance
  metadata, runtime context normalization, and compiled provider-policy facets on the plan and each
  task.
- Expose the canonical compiled runtime surface publicly and split it by concern:
  `runtime.compiled.artifacts`, `runtime.compiled.plan`, and `runtime.compiled.source`.
- Keep `build_export_payload()` as an adapter-internal payload primitive, but make it serialize the
  canonical compilation plan instead of acting as the semantic owner itself.
- Add one provider-shaped payload helper that reads compiled provider-policy facets directly so dict
  exports stop re-mapping metadata independently inside each platform adapter.
- Add one canonical provider registry for provider ids, optional Python packages, latest supported
  versions, local-stack image tags, export formats, and metadata-to-policy bindings. Package
  metadata, generated requirements, local Compose/Docker runtime tags, optional-dependency handles,
  adapter manifests, and provider-policy projection must converge on that registry instead of
  carrying parallel facts.
- Extend the same registry-backed rule beyond external orchestrators for the quant data platform.
  Stream/reactive SDKs belong to `di-effect-orchestration.runtime.integrations`, catalog/lineage
  SDKs belong to `di-effect-governance.runtime.integrations`, transform/quality SDKs belong to
  `di-effect-data.quality.integrations`, telemetry SDKs belong to
  `di-effect-observability.runtime.integrations`, AI SDKs belong to
  `di-effect-ai.providers.registry`, and plugin extension facts belong to the core `Manifest` plus
  the CLI entry-point group.
- Treat OpenLineage, OpenMetadata, DataHub, Marquez, dbt, Great Expectations, Soda, Kafka, RabbitMQ,
  Rx, OpenTelemetry, Prometheus, MCP, OpenAI, LangChain, LlamaIndex, and CLI plugins as distinct
  mechanisms. They are not a flat provider list and must not share one global registry.
- Split the provider runtime seam by semantic role instead of by provider: `runtime.providers.model`
  holds immutable descriptor/facet value models, `runtime.providers.projection` derives manifests
  and export-format validation from descriptors, `runtime.providers.dependencies` derives lazy
  optional dependency probes, and `runtime.providers.registry` remains the only static provider fact
  authority.
- Add `build_projection_bundle()` so one entrypoint can project many provider surfaces from one
  explicitly precompiled orchestration source without repeated semantic compilation.
- Let adapters project the shared plan into provider-native artifacts. Airflow owns DAG authoring
  and asset-aware schedule bindings, Dagster owns job or definitions projections, Prefect owns flow
  and deployment-oriented projections, and DolphinScheduler owns process-definition payloads.
- Keep the compile boundary explicit in API shape: public adapter `export()` surfaces project only
  `CompiledOrchestrationSource` values, while raw `PipelineSpec` compilation stays in
  `compile_orchestration_source()`. `build_projection_bundle()` remains projection-only over a
  precompiled source.
- Converge tracked tool surfaces on the canonical adapters. Dagster and Prefect repo tooling must
  stop building provider-native graphs directly from `PipelineSpec`, and tracked tool entrypoints
  should precompile explicitly before calling `adapter.export(...)`.
- Track package-internal dependency directions for `di-effect-orchestration` so `contracts`,
  `runtime.compiled`, `runtime`, `runtime.export`, and `platforms` remain a real layered boundary.
- Keep external orchestrator execution optional and separate from the durable worker seam. Any
  richer provider-native artifact remains an external control-plane projection, not a new kernel
  executor.

---

## Risks / Trade-offs

- Risk: the shared compilation plan becomes a second runtime model instead of an adapter-facing
  projection layer. Mitigation: keep it strictly adapter-facing, derived from `PipelineSpec`, and
  explicitly separate from the execution-oriented worker seam already owned by Temporal.
- Risk: richer provider-native exports drift because optional dependencies are unavailable in the
  default test environment. Mitigation: keep dict exports deterministic without optional packages,
  add stubbed native-object tests per adapter, and preserve lazy imports.
- Risk: tool convergence breaks provider-specific demos that depended on script-local graph code.
  Mitigation: preserve repo-local task factories where needed, but move graph construction itself
  back under the adapter owner.
- Risk: destructive refactor expands too far into unrelated orchestration or example code.
  Mitigation: constrain the change to adapter-facing compile and projection surfaces plus the
  tracked tool entrypoints that bypass them.

---

## Migration Plan

- create and route the OpenSpec change to `pipeline-ir`
- implement the canonical orchestration compilation layer and switch payload exports to it
- publish the compiled runtime model surface and add compile-once/project-many bundle helpers
- refactor each external orchestrator adapter to consume the shared plan and emit richer provider
  projections without eager optional imports
- route adapter manifests, format validation, and optional dependency probes through registry-backed
  provider projection/dependency seams
- rewire tracked Airflow, Dagster, Prefect, and DolphinScheduler tool surfaces onto explicit
  precompile plus canonical adapter projection
- add repository policy coverage for package-internal orchestration dependency directions
- add drift tests for package-local integration registries, pyproject optional extras, generated
  requirement profiles, MCP runtime defaults, and plugin manifest scaffolds
- update ADR-035, guides, and contract tests, then validate with focused pytest plus
  `openspec validate --changes`

---

## Open Questions

- whether a subsequent follow-up should extract provider-specific execution facades for example
  stacks that want to run real step IO inside Dagster or Prefect rather than skeleton proof flows
