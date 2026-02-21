# 06.01 Unified Optimization Strategy

- **Version**: 1.0
- **Last Updated**: 2026-01-30
- **Status**: Complete
- **Reference map**: [../../guides/data-platform/00_INTRO/02_OVERVIEW.md](../../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Section Goal**: Provide a dialectical, system-level optimization plan that deepens SSOT/MECE/DRY/SOLID while improving performance, testability, maintainability, observability, agility, convenience, and extensibility.

______________________________________________________________________

## 1. Dialectical Analysis (Thesis → Antithesis → Synthesis)

> **Section Goal**: Expose core contradictions and synthesize stable architectural axioms.

| Tension                     | Thesis              | Antithesis            | Synthesis (Axiom)                               |
| --------------------------- | ------------------- | --------------------- | ----------------------------------------------- |
| Speed vs. Clarity           | Inline fast paths   | Abstractions slow     | **Kernelized fast paths + explicit plan cache** |
| Flexibility vs. Consistency | Many ad-hoc APIs    | Single strict API     | **Spec/Plan/Runner protocol with adapters**     |
| Observability vs. Overhead  | Trace everything    | Sampling loses detail | **Event envelope + sampling by policy**         |
| DX vs. Purity               | Convenience helpers | Semantic drift        | **Thin stdlib on core semantics**               |
| Extensibility vs. Stability | Plugin free-for-all | Rigid contracts       | **Small, versioned extension points**           |

______________________________________________________________________

## 2. Kernelized Architecture (SSOT/MECE)

> **Section Goal**: Define a minimal, stable core and explicit extension lanes.

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
  direction TB
  K["Kernel"]
  N["Normalize"]
  P["Policy"]
  S["Spec Plan"]
  R["Runner"]
  E["Event"]
 end
 subgraph Ext["Extensions"]
  direction TB
  Std["Stdlib"]
  Perf["Perf"]
  Obs["Observability"]
  Data["Data"]
 end
 K --> N --> P --> S --> R --> E
 S --> Std
 S --> Data
 R --> Perf
 E --> Obs
 classDef layer1 fill:#fafafa,stroke:#424242,stroke-width:2px,color:#212121
 classDef layer2 fill:#f5f5f5,stroke:#616161,stroke-width:2px,color:#212121
 class K,N,P,S,R,E layer1
 class Std,Perf,Obs,Data layer2
```

______________________________________________________________________

## 3. Unified Mechanisms (SSOT Targets)

> **Section Goal**: Identify the small set of mechanisms that absorb duplication.

| Mechanism          | Scope                  | SSOT Target                       | Notes                     |
| ------------------ | ---------------------- | --------------------------------- | ------------------------- |
| `Normalize`        | All keys/types/names   | Single source of canonicalization | No local variants         |
| `Policy`           | Validation/constraints | Single rule engine                | Emits `Issue` only        |
| `Spec/Plan/Runner` | Build/compile/execute  | One protocol for all flows        | DI + Data + Orchestration |
| `Event`            | Logging/metrics/traces | One event envelope                | Policy-driven sampling    |

______________________________________________________________________

## 4. Optimization Matrix (7 Dimensions)

> **Section Goal**: Map design moves to measurable outcomes.

| Dimension       | Design Move                    | Metric                     |
| --------------- | ------------------------------ | -------------------------- |
| Performance     | Cached plans + micro-ops       | p95 latency, alloc count   |
| Testability     | Pure cores + injected time/env | flaky rate, mutation score |
| Maintainability | Kernel + strict boundaries     | defect density             |
| Observability   | Event envelope + sampling      | trace coverage             |
| Agility         | Protocol-based adapters        | change lead time           |
| Convenience     | Thin stdlib helpers            | onboarding time            |
| Extensibility   | Versioned extension points     | plugin break rate          |

______________________________________________________________________

## 5. Execution Plan (Phased)

> **Section Goal**: Provide a minimal-risk, maximal-impact rollout.

1. **Normalize Plane**: move all normalize logic into `core.normalize`, refactor callers.
1. **Policy Plane**: unify validators and metadata rules into one policy engine.
1. **Spec/Plan/Runner Plane**: one protocol for compilation/execution.
1. **Event Plane**: standardize event envelope and sampling policy.
1. **Perf Guards**: merge retry/bulkhead/timeout/circuit into guard chain.

______________________________________________________________________

## 6. Guardrails (Non-Negotiables)

> **Section Goal**: Define hard constraints that preserve SSOT/MECE/DRY.

- **No re-export**: call the SSOT source directly.
- **No hidden state**: any implicit state must be injectable.
- **No duplicate normalize**: only `core.normalize`.
- **No duplicate issue creation**: only `validators.issue`.
- **No ad-hoc execution**: all execution through Spec/Plan/Runner.

______________________________________________________________________

## 7. Risks and Mitigations

> **Section Goal**: make trade-offs explicit and testable.

| Risk                | Impact                  | Mitigation                   |
| ------------------- | ----------------------- | ---------------------------- |
| Over-generalization | Slow dev cycles         | Phase gates + minimal kernel |
| Over-abstraction    | Performance regressions | plan cache + profiling gates |
| Policy bloat        | Complex rules           | rule registry + audit tests  |

______________________________________________________________________

## 8. Breaking Change Policy (Allowed)

> **Section Goal**: enforce clean cuts and avoid shim debt.

- Remove redundant wrappers; keep only SSOT implementations.
- Replace duplicated interfaces with protocol adapters.
- Prefer removal over backward shims unless required by tests.

______________________________________________________________________

## 9. Acceptance Checklist

> **Section Goal**: the system is "done" when all checks pass.

- All normalization logic centralized.
- All validation issues created via `issue(...)`.
- All execution flows follow Spec/Plan/Runner.
- Observability uses a single event envelope.
- Perf guard chain replaces ad-hoc wrappers.
