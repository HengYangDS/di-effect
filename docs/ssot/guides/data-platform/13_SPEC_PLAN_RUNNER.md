# Data Platform - Spec/Plan/Runner Architecture

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Guides Index](../README.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](README.md#data-platform---overview)

---

## Contents

- [Spec/Plan/Runner Protocol](#specplanrunner-protocol)
- [Data Platform Canonical Mapping](#data-platform-canonical-mapping)
- [Cross-Scenario Alignment](#cross-scenario-alignment)
- [Deterministic Compile Rules](#deterministic-compile-rules)
- [Coverage Matrix](#coverage-matrix)
- [Next Steps](#next-steps)

---

## Spec/Plan/Runner Protocol

> **Goal**: one execution protocol for all data-platform runs, adapters, and audits.

Reference map:

- Dao -> Fa -> Shu -> Yong in [Data Platform - Overview](README.md#data-platform---overview).
- Full-picture SSOT in
  [Full Picture and Progress Control](../../planning/00/04_FULL_PICTURE_PROGRESS.md).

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

## Data Platform Canonical Mapping

| Concept               | Canonical Artifact                                                                | Evidence                                                                                                                                                                      |
| --------------------- | --------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Pipeline spec         | `PipelineSpec`, `StepSpec`                                                        | `packages/di-effect-data/src/di_effect_data/pipeline/spec/core.py`, `docs/ssot/guides/data-platform/01_DSL.md`, `docs/ssot/adr/current/ADR-034-PIPELINE_DSL_SPECIFICATION.md` |
| Plan                  | `PipelinePlan`, `PipelineCompiler.compile_spec`                                   | `packages/di-effect-data/src/di_effect_data/pipeline/plan.py`                                                                                                                 |
| Runner                | `PipelineRunner.run_plan` -> `Injector.run`                                       | `packages/di-effect-data/src/di_effect_data/pipeline/plan.py`, `packages/di-effect-core/src/di_effect_core/compiler/spec_plan.py`                                             |
| Metadata policy SSOT  | `di_effect_data/pkgdata/policy/registry.toml` + Policy DSL - Metadata Keys mirror | `packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml`, `docs/ssot/guides/data-platform/90_APPENDIX.md`, [SSOT-11](../reference/05_RUNBOOK_REGISTRY.md)    |
| Policy validation     | `validate_metadata` with policy engine                                            | `packages/di-effect-data/src/di_effect_data/metadata_validation.py`, `docs/ssot/core/05_IMPLEMENTATION_ROADMAP.md`                                                                  |
| Orchestrator export   | Adapter contracts compile PipelineSpec to native artifacts                        | `docs/ssot/guides/data-platform/03_ADAPTERS.md`                                                                                                                               |
| Script registry       | immutable script artifacts + hash pin                                             | `packages/di-effect-data/src/di_effect_data/script_registry.py`, `docs/ssot/guides/data-platform/07_OPERATIONS/01_PLATFORM_BASELINE.md`                                       |
| Observability signals | event envelope + hook schema                                                      | `docs/ssot/adr/current/ADR-027-HOOK_CONTRACTS.md`, `docs/ssot/guides/data-platform/06_GOVERNANCE_OBSERVABILITY.md`                                                            |
| Run context           | `RunContext` (PIT, calendar, symbology, universe)                                 | `docs/ssot/guides/data-platform/14_DOMAIN_MODELING.md`                                                                                                                        |

---

## Cross-Scenario Alignment

> **Goal**: Confirm Spec/Plan/Runner is the shared substrate across scenarios.

Key takeaways:

- The protocol is identical for data, ML, research, BI, and AI; scenarios only add metadata keys and
  adapters.
- Deterministic compile and Result boundaries remain the invariant regardless of orchestration
  target.
- See Unified Substrate Matrix in [Data Platform - Appendix](90_APPENDIX.md) for the shared contract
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
  `release.version` is required (SSOT-21).
- When `run.context.required=true` (or `require_run_context=True`), missing RunContext fails
  validation (use for PIT and multi-market runs).
- RunContext must include `calendar_id`, `symbology_id`, and `universe_id` when adapters enable
  reference services.

Canonical references:

- `docs/ssot/adr/current/ADR-034-PIPELINE_DSL_SPECIFICATION.md`
- `packages/di-effect-data/src/di_effect_data/pipeline/spec/core.py`
- `packages/di-effect-data/src/di_effect_data/pipeline/plan.py`
- `packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml`

---

## Coverage Matrix

| Coverage item                              | Canonical artifact                                                | Evidence                                                                                                                                                                   |
| ------------------------------------------ | ----------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Dao -> Fa -> Shu -> Yong (Fa only runtime) | Core layers + compile-to-core rule                                | `docs/ssot/planning/00/04_FULL_PICTURE_PROGRESS.md`, `docs/ssot/core/01_ARCHITECTURE_LAYERS.md`                                                                                  |
| Canonical SSOT model                       | PipelineSpec/StepSpec, policy registry, hook schema, doc registry | `docs/ssot/planning/00/04_FULL_PICTURE_PROGRESS.md`, `docs/ssot/REGISTRY.md`, `docs/ssot/adr/current/ADR-034-PIPELINE_DSL_SPECIFICATION.md`                                |
| DSL minimalism + deterministic compile     | Edge normalization + stable order + metadata precedence           | `packages/di-effect-data/src/di_effect_data/pipeline/plan.py`, `docs/ssot/adr/current/ADR-034-PIPELINE_DSL_SPECIFICATION.md`                                               |
| Metadata SSOT + lint                       | Registry TOML + Policy DSL - Metadata Keys mirror + lint script   | `packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml`, `docs/ssot/guides/data-platform/90_APPENDIX.md`, [SSOT-11](../reference/05_RUNBOOK_REGISTRY.md) |
| Progress snapshot + update protocol        | Alignment + closed-loop checklists                                | `docs/ssot/planning/00/02_SSOT_ALIGNMENT_CHECKLIST.md`, `docs/ssot/planning/00/03_CLOSED_LOOP_CHECKLIST.md`                                                                |
| Doc registry                               | Single doc index                                                  | `docs/ssot/REGISTRY.md`                                                                                                                                                    |

---

## Next Steps

- Follow the global priority list in
  [Full Picture and Progress Control](../../planning/00/04_FULL_PICTURE_PROGRESS.md) (publish + CI
  tier boundaries; profiling + label normalization; rollout templates + CDC/PIT smoke tests).
- Extend adapter parity tests to assert Spec/Plan/Runner invariants (local run vs export ordering +
  Result boundary).
- Add compiler determinism tests for edge normalization and metadata precedence.
- Keep reference scenario framing aligned with 00_04 and README.md#data-platform---overview.
- Keep policy registry and Policy DSL - Metadata Keys aligned; validate with SSOT-11 in
  [Runbook Registry](../reference/05_RUNBOOK_REGISTRY.md).

