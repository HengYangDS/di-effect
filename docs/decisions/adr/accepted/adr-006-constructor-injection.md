---
id: ADR-006-constructor-injection
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-21
decision_version: 2.3
decision_changed: 2026-01-29
record_reviewed: 2026-05-13
summary: Constructor Injection Strategy
supersedes:
superseded_by:
links:
---

# ADR-006: Constructor Injection Strategy

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Decision Version**: 2.3
- **Decision Change Date**: 2026-01-29
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines the core injection strategy; user construction flows may
> differ; it applies to [di-effect-core](../../../../packages/di-effect-core/README.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Dependencies are explicit in constructors; registration is a separate concern.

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

Injection must balance explicit dependency declaration with usability. Hidden injection reduces
testability and type clarity.

Constructor injection keeps dependencies explicit and alignable with static type checking, which is
required for long-term maintainability.

---

## Problem Statement

**Core Question**: How can the framework enforce explicit dependencies without excessive
boilerplate?

### First-Principles Requirements - Invariants

- **Explicitness**: Dependencies are visible in the constructor signature.
- **Testability**: Objects can be instantiated with explicit inputs.

### Functional Requirements

- **Static analysis**: Type checkers can infer dependencies from signatures.
- **Consistency**: Injection aligns with the registration mechanism.
- **Minimal overhead**: No runtime reflection beyond required construction.
- **Signature preservation**: Use makefun or wrapt for helpers that generate callables.
- **Constructor parity**: Registered provider signatures match the target constructor signature.
- **Signature caching**: Capture `inspect.signature` once at registration; reuse cached metadata.
- **Reflection safety**: Reject private/dunder parameters and varargs (`*args`, `**kwargs`) for
  dependency inference.
- **App-layer minimization**: Provide explicit registration helpers that reduce boilerplate without
  hiding dependencies.

### Assumptions

- **Type hints exist**: Constructor parameters are annotated for dependency discovery.
- **Registration is explicit**: Providers are registered via decorators or explicit calls.
- **Stable signatures**: Provider signatures do not mutate at runtime.

### Non-Goals

- **Field/property injection**: Only constructor injection is supported in core.
- **Service locator**: No hidden injector lookup inside constructors.
- **Runtime wiring DSLs**: No dynamic injection language in core.
- **Implicit discovery**: No auto-scan or magic registration in core; app code stays explicit.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Type Hints**: Public APIs must be typed
  ([Guidelines: Context + Rationale (Docs Mirror)][policy-context-rationale-code-standards]).
- **Immutability**: Core objects favor [`attrs.frozen`][external-api] where appropriate
  ([ADR-001](adr-001-immutability.md)).
- **TypeVar Policy**: Core type variables follow [ADR-009](adr-009-type-variable-management.md).
- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Typing portability**: Use stdlib typing surfaces directly; future typing-backport use requires a
  new governed Python portability contract; runtime backport wrappers are retired.
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).
- **Dependency reuse**: Use makefun/wrapt from [`pyproject.toml`](../../../../pyproject.toml) for
  signature-safe helpers.
- **Dependency policy**: Curated dependencies are allowed; zero-dependency is not a goal.

**Continued**:

- **Reflection safety**: Only inspect explicit constructors/callables; do not infer dependencies
  from magic/private names.
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../../pyproject.toml).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Constructor injection with explicit registration hooks.

### Key Properties Coverage

| Invariant    | How the design guarantees it                  |
| ------------ | --------------------------------------------- |
| Explicitness | Dependencies appear in constructor parameters |
| Testability  | Manual construction uses the same signature   |

---

## Rationale

### Service Locator

- **Strengths**: Low boilerplate.
- **Constraints**: Hidden dependencies and weak testability.

### Constructor Injection - Selected

- **Strengths**: Explicit dependencies and strong static typing.
- **Constraints**: More verbose signatures.

---

## Selection Guidance

- Use constructor injection for all core services.
- If boilerplate grows, improve registration helpers instead of hiding dependencies.
- Prefer explicit registration packs and typed config adapters for minimal app code; do not
  introduce facades.

### Derivation Steps - From Invariants to Design

1. Explicitness -> constructor injection for dependencies.
1. Testability -> avoid service locator and hidden dependencies.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Registry["Registry"]:::core
 Injector["Injector"]:::core
 Providers["Providers"]:::core
 Registry --> Injector
 Providers --> Injector
 end
 subgraph User["User layer"]
 direction TB
 Ctor["User constructors"]:::user
 Factories["Factories"]:::user
 end
 Ctor --> Providers
 Factories --> Providers
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: Only provider registration bridges user constructors into core; core never
inspects user objects outside registration.

---

## Impact Assessment

### Advantages

- **Clarity**: Dependencies are explicit and reviewable.
- **Testing**: Unit tests can construct objects directly.

### Risks and Mitigations

| Risk                     | Impact            | Level  | Mitigation                                |
| ------------------------ | ----------------- | ------ | ----------------------------------------- |
| Boilerplate growth       | Larger signatures | Medium | Provide registration helpers and examples |
| Implicit injection creep | Reduced clarity   | Medium | Code review and documentation rules       |

---

## Alternatives

| Option             | Assessment          | Conclusion  |
| ------------------ | ------------------- | ----------- |
| Service locator    | Hidden dependencies | Not adopted |
| Property injection | Breaks immutability | Not adopted |

---

## References

- **[ADR-005](adr-005-scope-abstraction.md)**: Scope abstraction
- **[ADR-009](adr-009-type-variable-management.md)**: TypeVar management

---

## Appendix

### Design Prototypes - Representative Examples

#### Signature-Preserving Provider Helper - Illustrative Only

```python
from typing import Callable, Any
import makefun

from di_effect_core.types import T


def provider(fn: Callable[..., T]) -> Callable[..., T]:
    """Mark a factory as a provider while preserving signature."""

    @makefun.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        return fn(*args, **kwargs)

    return wrapper
```

Notes:

- Signature preservation keeps DI graph resolution deterministic.
- Registration helpers should not hide dependencies; they only reduce boilerplate.

#### Registration Helper Sketch - Illustrative Only

```python
import inspect
from typing import Callable, Type

from di_effect_core.injector.variants.core import Injector

from di_effect_core.types import T


def register_ctor(injector: Injector, typ: Type[T], factory: Callable[..., T]) -> None:
    sig = inspect.signature(factory)
    injector.register(typ, factory=factory, signature=sig)
```

Notes:

- Use signature capture once at registration to avoid per-call reflection.
- Preserve constructor parameter names for deterministic resolution and overrides.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                        | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | ------------------------------------------------------ | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 2.3     | 2026-01-29 | Amended      | Reinforce app-layer minimization and dependency policy | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                         |
| 2.2     | 2026-01-26 | Amended      | Centralize ADR budget targets in BENCHMARK_SPEC        | Changes active ruling while preserving the decision identity.      | [Performance and Stability Targets](#performance-and-stability-targets) |
| 1.0     | 2026-01-21 | Accepted     | Initial constructor injection decision                 | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
[policy-context-rationale-code-standards]: ../../../../rules/guidelines/decision/context-rationale.md#code-standards
