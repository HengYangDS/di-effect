# ADR-006: Constructor Injection Strategy

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Updated**: 2026-01-29
- **Latest Version**: 2.3
- **Scope**: di-effect-core / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR defines the core injection strategy; user construction flows may differ; it applies to di-effect-core.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Dependencies are explicit in constructors; registration is a separate concern.

______________________________________________________________________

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
- [Version History](#version-history)

______________________________________________________________________

## Background

Injection must balance explicit dependency declaration with usability. Hidden injection reduces testability and type clarity.

Constructor injection keeps dependencies explicit and alignable with static type checking, which is required for long-term maintainability.

______________________________________________________________________

## Problem Statement

**Core Question**: How can the framework enforce explicit dependencies without excessive boilerplate?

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
- **Reflection safety**: Reject private/dunder parameters and varargs (`*args`, `**kwargs`) for dependency inference.
- **App-layer minimization**: Provide explicit registration helpers that reduce boilerplate without hiding dependencies.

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

**Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets). This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **Type Hints**: Public APIs must be typed (see [guidelines.md](../../rules/guidelines.md)).
- **Immutability**: Core objects favor di_effect_compat.attrs.frozen where appropriate (ADR-001).
- **TypeVar Policy**: Core type variables follow ADR-009.
- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in `tox.ini` `envlist` (see [tox.ini](../../../tox.ini)).
- **Backports**: Allowed; typing-only backports use `typing_extensions` (ADR-009).
- **Project Standard**: Use `di_effect_compat.attrs.frozen` for simple value objects; no dataclasses (see [guidelines.md](../../rules/guidelines.md)).
- **Dependency reuse**: Use makefun/wrapt from `pyproject.toml` for signature-safe helpers.
- **Dependency policy**: Curated dependencies are allowed; zero-dependency is not a goal.

**Continued**:

- **Reflection safety**: Only inspect explicit constructors/callables; do not infer dependencies from magic/private names.
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../pyproject.toml).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

______________________________________________________________________

## Decision

**Selected Approach**: Constructor injection with explicit registration hooks.

### Key Properties Coverage

| Invariant    | How the design guarantees it                  |
| ------------ | --------------------------------------------- |
| Explicitness | Dependencies appear in constructor parameters |
| Testability  | Manual construction uses the same signature   |

______________________________________________________________________

## Rationale

### Service Locator

- **Strengths**: Low boilerplate.
- **Constraints**: Hidden dependencies and weak testability.

### Constructor Injection - Selected

- **Strengths**: Explicit dependencies and strong static typing.
- **Constraints**: More verbose signatures.

______________________________________________________________________

## Selection Guidance

- Use constructor injection for all core services.
- If boilerplate grows, improve registration helpers instead of hiding dependencies.
- Prefer explicit registration packs and typed config adapters for minimal app code; do not introduce facades.

### Derivation Steps - From Invariants to Design

1. Explicitness -> constructor injection for dependencies.
1. Testability -> avoid service locator and hidden dependencies.

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

**Isolation Mechanism**: Only provider registration bridges user constructors into core; core never inspects user objects outside registration.

______________________________________________________________________

## Impact Assessment

### Advantages

- **Clarity**: Dependencies are explicit and reviewable.
- **Testing**: Unit tests can construct objects directly.

### Risks and Mitigations

| Risk                     | Impact            | Level  | Mitigation                                |
| ------------------------ | ----------------- | ------ | ----------------------------------------- |
| Boilerplate growth       | Larger signatures | Medium | Provide registration helpers and examples |
| Implicit injection creep | Reduced clarity   | Medium | Code review and documentation rules       |

______________________________________________________________________

## Alternatives

| Option             | Assessment          | Conclusion  |
| ------------------ | ------------------- | ----------- |
| Service locator    | Hidden dependencies | Not adopted |
| Property injection | Breaks immutability | Not adopted |

______________________________________________________________________

## References

- **ADR-005**: Scope abstraction
- **ADR-009**: TypeVar management

______________________________________________________________________

## Appendix

### A. Design Prototypes - Representative Examples

#### A1. Signature-Preserving Provider Helper - Illustrative Only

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

#### A2. Registration Helper Sketch - Illustrative Only

```python
import inspect
from typing import Callable, Type

from di_effect_core.injector.core import Injector

from di_effect_core.types import T

def register_ctor(injector: Injector, typ: Type[T], factory: Callable[..., T]) -> None:
    sig = inspect.signature(factory)
    injector.register(typ, factory=factory, signature=sig)
```

Notes:

- Use signature capture once at registration to avoid per-call reflection.
- Preserve constructor parameter names for deterministic resolution and overrides.

______________________________________________________________________

## Version History

| Version | Date       | Change                                                 |
| ------- | ---------- | ------------------------------------------------------ |
| 2.3     | 2026-01-29 | Reinforce app-layer minimization and dependency policy |
| 2.2     | 2026-01-26 | Centralize ADR budget targets in BENCHMARK_SPEC        |
| 1.0     | 2026-01-21 | Initial constructor injection decision                 |
