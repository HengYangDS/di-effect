# 00.04 - Full Picture and Progress Control

- **Document Series**: 00 Planning (Part 4/4)
- **Previous**: [03_CLOSED_LOOP_CHECKLIST.md](03_CLOSED_LOOP_CHECKLIST.md)
- **Next**: -
- **Reading Time**: 15 minutes
- **Last Updated**: 2026-02-06
- **Status**: Active (SSOT progress tracking)
- **Version**: 0.3
- **Decision Date**: 2026-02-06
- **Scope**: First-principles architecture map, DSL/graph SSOT, progress ledger
- **Owner**: Architecture Committee

## 1. Executive Summary

> **Section Goal**: Provide a full-picture map and a visible progress ledger.

This document binds first-principles design to execution tracking. It answers
"where we are" and "what is next" while preserving SSOT, MECE, DRY, and SOLID.

Key outcomes:
- Dao -> Fa -> Shu -> Yong layers map the philosophy to the implementation.
- Canonical models are explicit; DSL is sugar, not a second truth.
- Progress tracking is centralized with clear update rules and evidence pointers.

## 2. First-Principles Architecture (Dao -> Fa -> Shu -> Yong)

> **Section Goal**: Map philosophy to implementable layers and package boundaries.

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart TB
 Dao["Dao Principles"]
 Fa["Fa Contracts"]
 Shu["Shu Tools"]
 Yong["Yong Solutions"]
 Dao --> Fa --> Shu --> Yong
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 classDef layer3 fill:#eeeeee,stroke:#757575,stroke-width:2px,color:#212121
 classDef highlight fill:#e8eaf6,stroke:#5c6bc0,stroke-width:2px,color:#1a237e
 class Dao layer1
 class Fa layer2
 class Shu layer3
 class Yong highlight
```

| Layer | Meaning | SSOT Anchors | Primary Artifacts |
| --- | --- | --- | --- |
| Dao | Principles + invariants | guidelines.md, ADRs | SSOT rules, invariants, scope policies |
| Fa | Contracts + runtime boundary | core docs (01-04) | Result/Effect/Computation, DI graph, scope |
| Shu | Tools + composition | compat + stdlib + DSL | config, casting, logging, pipeline DSL |
| Yong | Solutions + verticals | extensions + data platform | dataeng, orchestration, observability |

**Rule**: Fa is the only runtime engine. Shu and Yong compile into Fa; they do
not add new runtime layers.

## 3. Canonical SSOT Model

> **Section Goal**: Define the single authoritative artifacts per concept.

| Concept | Canonical Artifact | Owner | Notes |
| --- | --- | --- | --- |
| Runtime semantics | Result/Effect/Computation | di-effect-core | One engine only |
| Dependency graph | DependencyGraph + DepKey | di-effect-core | Explicit TypeKey/NameKey |
| Pipeline structure | PipelineSpec + StepSpec | di-effect-data | Stable schema, compile-only |
| Metadata policy | MetadataPolicy + registry | di-effect-data | Validation order fixed |
| Observability signals | Hook payloads + schema | di-effect-core | Exporters are extensions |
| Doc index | DOC_REGISTRY.md | Architecture Committee | SSOT registry for all docs |

SSOT rules:
- One canonical artifact per concept; all sugar compiles into it.
- Canonical artifacts carry stable IDs and metadata for observability.
- No re-export layers; import from the owning package directly.

Data platform execution protocol detail: [guides/data-platform/13_SPEC_PLAN_RUNNER.md](../../guides/data-platform/13_SPEC_PLAN_RUNNER.md).

## 4. DSL Minimalism and Deterministic Compile

> **Section Goal**: Minimize syntax while preserving explicitness and debuggability.

Design rules:
1. Canonical edges live in EdgeSpec; DSL is a sugar layer only.
2. DSL expressions compile into EdgeSpec with `edge_origin` metadata.
3. Linear flows may omit explicit edges; the compiler expands deterministically.
4. The compiled graph is immutable and hash-stable (same input -> same output).

```python
# Pseudocode: DSL sugar -> canonical edges + origin metadata.
spec = pipeline(
    steps=[extract, transform, load_a, load_b],
    edges=flow(extract >> transform >> [load_a, load_b]),
)
compiled = compile_pipeline(spec)
assert compiled.edges == [
    ('extract', 'transform'),
    ('transform', 'load_a'),
    ('transform', 'load_b'),
]
assert compiled.edge_meta[('extract', 'transform')].origin == 'flow'
```

**Result**: minimal author syntax, explicit canonical graph, deterministic compile,
and stable debugging/observability anchors.

## 5. Progress Snapshot (Single Source)

> **Section Goal**: Provide an at-a-glance progress map with evidence.

Status derives from the SSOT checklists and test reports. Update here only
when the underlying evidence changes.

| Area | Status | Evidence | Notes |
| --- | --- | --- | --- |
| Core + compat + stdlib | Complete | 00_02, 00_03 | Runtime contracts closed |
| Tier 2-5 extensions | Complete | 00_01, 00_02, 00_03 | Adapters are extension-only |
| Data platform guides | Complete | guides/data-platform | SSOT docs + PoCs |
| Quality gates | Complete | scripts/run_policy.py | Coverage + policy gates |
| Test matrix (py36-py313) | Complete | var/evidence/2026-02-06_104708/matrix | 0 skips, Allure per version |
| Integration stack + connector tests | Complete | var/evidence/2026-02-06_111207/integration-suite.log | Docker compose stack + pytest integration |
| Data platform examples + e2e | Complete | var/evidence/2026-02-06_111207/data-platform-e2e.log | Stage 0/1 examples + quant daily e2e |

## 6. Progress Update Protocol

> **Section Goal**: Keep doc-driven execution and avoid drift.

Update order:
1. Update SSOT doc (design change).
2. Implement code (compile to canonical artifacts).
3. Run policy gates and tests.
4. Update this progress snapshot and the alignment checklist.
5. Refresh doc counts.

**Source of truth**: `02_SSOT_ALIGNMENT_CHECKLIST.md` for alignment and
`03_CLOSED_LOOP_CHECKLIST.md` for closure evidence.

## 7. Next Actions (P0-P2)

> **Section Goal**: Keep a clear, prioritized short-term focus.

P0:
- Publish packages once registry credentials are available.
- Enforce tier dependency boundaries in CI on every push.

P1:
- Deepen compilation/cache profiling for hot paths (perf only, evidence-driven).
- Normalize observability labels across tiers.

P2:
- Expand migration/enterprise rollout templates.
- Maintain data-platform CDC/PIT PoC smoke tests.

## 8. Version History

| Version | Date | Notes |
| --- | --- | --- |
| 0.3 | 2026-02-06 | Add integration + data platform example evidence |
| 0.1 | 2026-02-03 | Add full-picture map + progress ledger |
