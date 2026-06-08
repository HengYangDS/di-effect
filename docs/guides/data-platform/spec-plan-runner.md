# Spec Plan Runner

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../README.md)

This routing note preserves a historical data-platform planning entrypoint required by current
policy gates.

---

## Canonical Successors

> **Goal**: one execution protocol for all data-platform runs, adapters, and audits.

Reference map:

- Tao -> Contracts -> Tools -> Applications in
  [Data Platform - Overview](README.md#data-platform---overview).
- Full-picture SSOT in
  [Architecture Map and Progress Ledger][planning-eco-004-architecture-map-and-progress-ledger].

```mermaid
%%{init: {"flowchart": {"defaultRenderer": "dagre"}}}%%
flowchart LR
  DSL["DSL sugar"] --> Spec["PipelineSpec"]
  Spec -->|compile_spec| Plan["PipelinePlan"]
  Plan -->|run_plan| Runner["Runner / Export"]
  Runner -->|local| Injector["Injector"]
  Injector --> Computation["Computation"]
  Computation --> Result["Result + Envelope"]
  Spec -.metadata validate.-> Policy["Policy registry"]
```

Key points:

- Pipeline edges are explicit (`PipelineSpec.edges`) and remain separate from DI dependencies
  (StepSpec.fn signature); PipelineSpec/builders infer edges from `inputs/outputs` and merge with
  explicit edges.
- Prefer implicit edges when `inputs/outputs` already imply the same topology; reserve explicit
  edges for non-IO control dependencies.
- Spec/Plan/Runner is a protocol in core; PipelineCompiler and PipelineRunner are data-platform
  implementations.
- Compilation validates metadata policies and fixes deterministic ordering before any execution.
- Execution stays inside core Injector/Computation/Result; adapters only export or orchestrate.
- RunContext is required for PIT-sensitive runs; enforce with `run.context.required=true` (or
  `pipeline(..., require_run_context=True)`) and adapters must preserve it in exports.

---

## Notes

| Concept                | Canonical Artifact                                                                                                                                                                                                                        | Evidence                                                                                                                                                                                                                                                                                                     |
| ---------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Pipeline spec          | `PipelineSpec`, `StepSpec`                                                                                                                                                                                                                | [packages/di-effect-data/src/di_effect_data/pipeline/spec/core.py](../../../packages/di-effect-data/src/di_effect_data/pipeline/spec/core.py), [Data Platform - DSL Core](dsl.md), [ADR-034: Pipeline DSL Specification](../../adr/accepted/adr-034-pipeline-dsl-specification.md)                           |
| Plan                   | `PipelinePlan`, `PipelineCompiler.compile_spec`                                                                                                                                                                                           | [packages/di-effect-data/src/di_effect_data/pipeline/plan/compiled.py](../../../packages/di-effect-data/src/di_effect_data/pipeline/plan/compiled.py), [packages/di-effect-data/src/di_effect_data/pipeline/plan/compiler.py](../../../packages/di-effect-data/src/di_effect_data/pipeline/plan/compiler.py) |
| Runner                 | `PipelineRunner.run_plan` -> `Injector.run`                                                                                                                                                                                               | [packages/di-effect-data/src/di_effect_data/pipeline/plan/runner.py](../../../packages/di-effect-data/src/di_effect_data/pipeline/plan/runner.py), [packages/di-effect-core/src/di_effect_core/compiler/spec_plan.py](../../../packages/di-effect-core/src/di_effect_core/compiler/spec_plan.py)             |
| Metadata policy SSOT   | [packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml](../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml) + [Policy DSL - Metadata Keys](appendix.md#policy-dsl---metadata-keys) mirror | [packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml](../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml), [Data Platform - Appendix](appendix.md), [SSOT-11](../reference/runbook-registry.md)                                                            |
| Policy validation      | `validate_metadata` with policy engine                                                                                                                                                                                                    | [packages/di-effect-data/src/di_effect_data/metadata/validation/workflow.py](../../../packages/di-effect-data/src/di_effect_data/metadata/validation/workflow.py), [packages/di-effect-core/src/di_effect_core/policy/engine.py](../../../packages/di-effect-core/src/di_effect_core/policy/engine.py)       |
| Orchestrator export    | Adapter contracts compile PipelineSpec to native artifacts                                                                                                                                                                                | [Data Platform - Orchestration Adapters](adapters.md)                                                                                                                                                                                                                                                        |
| Code artifact registry | immutable code artifacts + hash pin                                                                                                                                                                                                       | [packages/di-effect-data/src/di_effect_data/artifacts/code/registry.py](../../../packages/di-effect-data/src/di_effect_data/artifacts/code/registry.py), [Data Platform - Operations](operations.md)                                                                                                         |
| Observability signals  | event envelope + hook schema                                                                                                                                                                                                              | [ADR-027: Hook Contracts](../../adr/accepted/adr-027-hook-contracts.md), [Data Platform - Governance and Observability](governance-observability.md)                                                                                                                                                         |
| Run context            | `RunContext` (PIT, calendar, symbology, universe)                                                                                                                                                                                         | [packages/di-effect-data/src/di_effect_data/runtime/context.py](../../../packages/di-effect-data/src/di_effect_data/runtime/context.py), [Runtime Semantics Alignment](data-platform-overview.md#runtime-semantics-alignment)                                                                                |

---

## Cross-Scenario Alignment

> **Goal**: Confirm Spec/Plan/Runner is the shared substrate across scenarios.

Key takeaways:

- The protocol is identical for data, ML, research, BI, and AI; scenarios only add metadata keys and
  adapters.
- Deterministic compile and Result boundaries remain the invariant regardless of orchestration
  target.
- See Unified Substrate Matrix in [Data Platform - Appendix](appendix.md) for the shared contract
  matrix.

---

## Deterministic Compile Rules

- Edges are normalized, deduped, and sorted; invalid edges fail validation.
- Step order is derived via topological sort of the pipeline graph.
- Spec objects are immutable; compilation produces a stable `PipelinePlan` with fixed `order` and
  `edges`.
- Step metadata overrides pipeline metadata by key; no deep merge.
- Policy keys are validated against the policy registry SSOT; CI is strict, runtime warns and
  preserves unknown keys.
- When `inputs/outputs` include `ds://` datasets, `dataset.id` must match one of them and
  `release.version` is required by the pipeline spec validation policy in
  [`.config/tooling/repo/pipeline_specs.toml`][config-pipeline-spec-validation].
- When `run.context.required=true` (or `require_run_context=True`), missing RunContext fails
  validation (use for PIT and multi-market runs).
- RunContext must include `calendar_id`, `symbology_id`, and `universe_id` when adapters enable
  reference services.

Canonical references:

- [ADR-034: Pipeline DSL Specification][adr-034-pipeline-dsl-specification]
- [packages/di-effect-data/src/di_effect_data/pipeline/spec/core.py][implementation-core-implementation]
- [packages/di-effect-data/src/di_effect_data/pipeline/plan/compiled.py][implementation-compiled-implementation]
- [packages/di-effect-data/src/di_effect_data/pipeline/plan/compiler.py][implementation-compiler-implementation]
- [packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml][registry-policy-registry-config]

---

## Coverage Matrix

| Coverage item                                                      | Canonical artifact                                                                                        | Evidence                                                                                                                                                                                                                                                                                                                                                                                                      |
| ------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Tao -> Contracts -> Tools -> Applications (contracts-only runtime) | Core layers + compile-to-core rule                                                                        | [Architecture Map and Progress Ledger](../../planning/archive/eco-004-architecture-map-and-progress-ledger.md), [Architecture Layers](../../architecture/architecture-layers.md)                                                                                                                                                                                                                              |
| Canonical SSOT model                                               | PipelineSpec/StepSpec, policy registry, hook schema, doc registry                                         | [Architecture Map and Progress Ledger](../../planning/archive/eco-004-architecture-map-and-progress-ledger.md), [REGISTRY - Document Registry (SSOT)](../../operations/registry-guide.md), [ADR-034: Pipeline DSL Specification](../../adr/accepted/adr-034-pipeline-dsl-specification.md)                                                                                                                    |
| DSL minimalism + deterministic compile                             | Edge normalization + stable order + metadata precedence                                                   | [packages/di-effect-data/src/di_effect_data/pipeline/plan/compiler.py](../../../packages/di-effect-data/src/di_effect_data/pipeline/plan/compiler.py), [packages/di-effect-data/src/di_effect_data/pipeline/plan/compiled.py](../../../packages/di-effect-data/src/di_effect_data/pipeline/plan/compiled.py), [ADR-034: Pipeline DSL Specification](../../adr/accepted/adr-034-pipeline-dsl-specification.md) |
| Metadata SSOT + lint                                               | Registry TOML + [Policy DSL - Metadata Keys](appendix.md#policy-dsl---metadata-keys) mirror + lint script | [packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml](../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml), [Data Platform - Appendix](appendix.md), [SSOT-11](../reference/runbook-registry.md)                                                                                                                                                             |
| Progress snapshot + update protocol                                | Alignment + closed-loop checklists                                                                        | [SSOT Alignment Checklist](../../planning/archive/eco-002-ssot-alignment-checklist.md), [Closed-Loop Checklist](../../planning/archive/eco-003-closed-loop-checklist.md)                                                                                                                                                                                                                                      |
| Doc registry                                                       | Single doc index                                                                                          | [REGISTRY - Document Registry (SSOT)](../../operations/registry-guide.md)                                                                                                                                                                                                                                                                                                                                     |

---

## Next Steps

- Follow the global priority list in
  [Architecture Map and Progress Ledger][planning-eco-004-architecture-map-and-progress-ledger]
  (publish + CI tier boundaries; profiling + label normalization; rollout templates + CDC/PIT smoke
  tests).
- Extend adapter parity tests to assert Spec/Plan/Runner invariants (local run vs export ordering +
  Result boundary).
- Add compiler determinism tests for edge normalization and metadata precedence.
- Keep reference scenario framing aligned with 00_04 and
  [README.md#data-platform---overview](README.md#data-platform---overview).
- Keep policy registry and [Policy DSL - Metadata Keys](appendix.md#policy-dsl---metadata-keys)
  aligned; validate with [SSOT-11](../reference/runbook-registry.md) in
  [Runbook Registry](../reference/runbook-registry.md).

[adr-034-pipeline-dsl-specification]: ../../adr/accepted/adr-034-pipeline-dsl-specification.md
[config-pipeline-spec-validation]: ../../../.config/tooling/repo/pipeline_specs.toml
[implementation-compiled-implementation]: ../../../packages/di-effect-data/src/di_effect_data/pipeline/plan/compiled.py
[implementation-compiler-implementation]: ../../../packages/di-effect-data/src/di_effect_data/pipeline/plan/compiler.py
[implementation-core-implementation]: ../../../packages/di-effect-data/src/di_effect_data/pipeline/spec/core.py
[planning-eco-004-architecture-map-and-progress-ledger]: ../../planning/archive/eco-004-architecture-map-and-progress-ledger.md
[registry-policy-registry-config]: ../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
