---
id: ADR-017-hkt-simulation
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-21
decision_version: 1.3
decision_changed: 2026-01-26
record_reviewed: 2026-05-13
summary: Higher-Kinded Types Simulation
supersedes:
superseded_by:
links:
---

# ADR-017: Higher-Kinded Types Simulation

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P2
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Decision Version**: 1.3
- **Decision Change Date**: 2026-01-26
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR addresses core type abstractions; Result and Effect are the only
> FP abstractions in core; user-defined HKT simulations remain out of scope; it applies to
> di-effect-core.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Core APIs use first-order generics and type-specific Protocols only.

---

## Table of Contents

- [Background](#background)
- [Problem Statement](#problem-statement)
- [Constraints](#constraints)
- [Decision](#decision)
- [Rationale](#rationale)
- [Selection Guidance](#selection-guidance)
- [Architecture Boundary](#architecture-boundary)

**Continued**:

- [Impact Assessment](#impact-assessment)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

HKT can unify Functor/Monad abstractions across core types, reducing combinator duplication. Python
lacks native HKT support, and most simulations rely on complex typing tricks or checker plugins.

For long-lived enterprise usage, toolchain compatibility and readability outweigh theoretical
completeness.

---

## Problem Statement

**Core Question**: Should the core introduce HKT simulation to unify type abstractions while
preserving toolchain compatibility?

### First-Principles Requirements - Invariants

- **Toolchain compatibility**: Works with standard type checkers without plugins.
- **Readability**: Core type signatures remain understandable by new contributors.
- **Zero overhead**: No runtime wrappers or dynamic dispatch.

### Functional Requirements

- Allow cross-type reuse where feasible.
- Keep TypeVar governance consistent ([ADR-009](adr-009-type-variable-management.md)).
- Preserve lawfulness for Result/Effect ([ADR-023](adr-023-result-type-definition.md),
  [ADR-002](adr-002-effect-five-layer.md)).
- Use Protocol-based reuse rather than new abstract base classes
  ([Guidelines: Implementation Reference (Docs
  Mirror)][policy-implementation-reference-structural-patterns-protocol-abc-composition]).

### Assumptions

- **Stdlib typing**: No checker plugins are available in production toolchains.
- **Protocol sufficiency**: Protocol-based reuse covers the majority of shared behaviors.
- **Readable signatures**: API readers favor clarity over type-level expressiveness.

### Non-Goals

- **HKT emulation**: No kind encodings or type-level emulation in core.
- **Runtime dictionaries**: No runtime typeclass registries.
- **Law enforcement**: Functor/Monad laws are not enforced at runtime.
- **FP adapter types in core**: IO/State/Reader/Writer live in extensions only.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Typing portability**: Use stdlib typing surfaces directly; future typing-backport use requires a
  new governed Python portability contract; runtime backport wrappers are retired.
- **Type system**: Use Python 3.12 stdlib `typing`; no type-checker plugins.
- **Project Standard**: Follow
  [Guidelines: Context + Rationale (Docs Mirror)][policy-context-rationale-type-system].
- **TypeVar Policy**: Core type variables follow [ADR-009](adr-009-type-variable-management.md).
- **FP Boundary**: Result and Effect are the only FP abstractions in core
  ([ADR-003](adr-003-effect-standardization.md)).
- **Dependency Policy**: Limit typing dependencies to stdlib; avoid external typing plugins in core.

**Continued**:

- **Dependency reuse**: Prefer mature packages in [`pyproject.toml`](../../../../pyproject.toml);
  avoid bespoke frameworks.
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../../pyproject.toml).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Do not implement HKT simulation in core (rejected proposal). Use first-order
generics and type-specific Protocols when the relevant scope requires it. This aligns with
[ADR-003](adr-003-effect-standardization.md): Result and Effect are the only FP abstractions in
core.

### Key Properties Coverage

| Invariant               | How the design guarantees it  |
| ----------------------- | ----------------------------- |
| Toolchain compatibility | No HKT encodings or plugins   |
| Readability             | Simple generics and Protocols |
| Zero overhead           | No runtime abstraction layers |

---

## Rationale

### HKT Simulation

- **Strengths**: Theoretical uniformity across core types.
- **Constraints**: Complex typing, lower readability, plugin dependence.

### First-Order Generics + Protocols - Selected

- **Strengths**: Standard tooling support and maintainable signatures.
- **Constraints**: Some combinator duplication.

---

## Selection Guidance

- Use concrete type methods first.
- If reuse appears in three or more places, introduce a type-specific Protocol.
- If cross-type reuse remains unsatisfied, record for 2.x evaluation.

### Derivation Steps - From Invariants to Design

1. Toolchain compatibility -> no HKT simulation in core.
1. Rule of Three -> Protocols for reuse.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Types["TypeVar registry"]:::core
 Effect["Effect[R, E, T]"]:::core
 Result["Result[E, T]"]:::core
 Types --- Effect
 Types --- Result
 end
 subgraph Extension["Extension"]
 direction TB
 P1["SupportsMap"]:::boundary
 P2["SupportsFlatMap"]:::boundary
 end
 subgraph User["User layer"]
 direction TB
 U1["Custom HKT sim"]:::user
 end
 Core --> Extension --> User
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: Core does not depend on user-defined HKT abstractions and keeps FP adapters
in extensions.

---

## Impact Assessment

### Advantages

- **Toolchain stability**: Works with standard checkers.
- **Maintainability**: Simpler signatures and easier onboarding.

### Risks and Mitigations

| Risk                      | Impact                      | Level  | Mitigation                             |
| ------------------------- | --------------------------- | ------ | -------------------------------------- |
| Reduced abstraction reuse | More combinator duplication | Medium | Rule of Three and Protocol-based reuse |

---

## Alternatives

| Option                | Assessment                   | Conclusion  |
| --------------------- | ---------------------------- | ----------- |
| HKT via Kind encoding | Complex and checker-specific | Not adopted |
| Mypy plugins          | Tooling lock-in              | Not adopted |
| Documentation only    | Insufficient for reuse       | Not adopted |

---

## References

- **[ADR-002](adr-002-effect-five-layer.md)**: Five-layer effect architecture
- **[ADR-003](adr-003-effect-standardization.md)**: Effect standardization
- **[ADR-009](adr-009-type-variable-management.md)**: TypeVar management
- **[ADR-023](adr-023-result-type-definition.md)**: Result type definition

---

## Appendix

### Design Prototypes - Representative Examples

#### Protocol Sketch - Illustrative Only

```python
from typing import Callable, Protocol, TypeVar

A = TypeVar("A")
B = TypeVar("B")


class SupportsMap(Protocol[A]):
    def map(self, f: Callable[[A], B]) -> "SupportsMap[B]":
        raise NotImplementedError("SupportsMap.map must be implemented")
```

Notes:

- Protocols are local reuse tools; they do not simulate HKT.
- Core uses first-order generics and concrete types only.

### Re-evaluation Triggers - 2.x

- Standard type checkers support HKT-equivalent syntax without plugins.
- At least two cross-type use cases cannot be expressed via Protocols.
- The change does not add runtime overhead or reduce readability.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                 | Impact                                                        | Evidence                                                                |
| ------- | ---------- | ------------ | ----------------------------------------------- | ------------------------------------------------------------- | ----------------------------------------------------------------------- |
| 1.3     | 2026-01-26 | Amended      | Centralize ADR budget targets in BENCHMARK_SPEC | Changes active ruling while preserving the decision identity. | [Performance and Stability Targets](#performance-and-stability-targets) |
| 1.0     | 2026-01-21 | Amended      | Rejected HKT simulation                         | Changes active ruling while preserving the decision identity. | [Decision](#decision) + [Rationale](#rationale)                         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[policy-context-rationale-type-system]: ../../../../rules/guidelines/decision/context-rationale.md#type-system
[policy-implementation-reference-structural-patterns-protocol-abc-composition]: ../../../../rules/guidelines/decision/implementation-reference.md#structural-patterns-protocol-abc-composition
