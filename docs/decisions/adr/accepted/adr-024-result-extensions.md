---
id: ADR-024-result-extensions
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-26
decision_version: 1.5
decision_changed: 2026-02-28
record_reviewed: 2026-05-13
summary: Optional Result Combinator Extensions
supersedes:
superseded_by:
links:
---

# ADR-024: Optional Result Combinator Extensions

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P2
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Decision Version**: 1.5
- **Decision Change Date**: 2026-02-28
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Modules /
  result.combinators + result.inspectors
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines non-core Result combinators and optional ergonomics;
> Result core semantics remain governed by [ADR-023](adr-023-result-type-definition.md).
>
> **Ops Note**: Extensions are opt-in imports; core remains the default surface.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Start from invariants and assumptions, then constraints and design; keep aliases and
> compatibility in scope only if explicitly adopted.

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

Result core is intentionally minimal to preserve explicit error boundaries, predictable composition,
and auditability. However, teams often need ergonomics such as `map_or` or `swap`, and some users
expect returns-style conveniences.

If these conveniences are placed in core, they expand the surface area and raise the cognitive load
for enterprise users. A separate extension module allows optional ergonomics without weakening core
guarantees.

---

## Problem Statement

**Core Question**: How do we provide optional Result ergonomics while preserving core semantics,
explicit boundaries, and low cognitive load for enterprise teams?

### First-Principles Requirements - Invariants

- **Semantic invariant**: Extensions must be definable in terms of core Result algebra without
  introducing new constructors or semantics.
- **Behavioral invariant**: Extensions must not introduce implicit exception capture, implicit
  truthiness, or metadata loss.

### Functional Requirements

- **Explicit boundaries**: Extension functions must be exact by default; Safe variants remain
  explicit and scoped.
- **No short aliases**: Avoid `ok/err` and synonym overloads in the extension surface.
- **Optional import**: Extensions must not be imported by default into core namespaces.
- **Composable**: Extensions must preserve short-circuit semantics and metadata propagation.
- **No overlap**: sequence/traverse stay in Result core
  ([ADR-023](adr-023-result-type-definition.md)); extensions only add derived ergonomics.

### Assumptions

- **Core authority**: [ADR-023](adr-023-result-type-definition.md) remains authoritative for Result
  semantics.
- **Enterprise usage**: Explicit naming is favored over brevity for reviewability.

### Non-Goals

- **Compat naming**: returns-style aliases (alias for flat_map, alt, lash) are not part of the
  default extension surface.
- **Do-notation**: Generator-based do-notation is out of scope due to plugin and control-flow
  complexity.
- **Async Result**: async variants remain outside di-effect-core.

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
- **Project Standard**: Use [`attrs.frozen`][external-api] with slots; no dataclasses; follow
  [Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate].
- **TypeVar Policy**: Must follow [ADR-009](adr-009-type-variable-management.md) TypeVar Registry
  and naming conventions.
- **Dependency Versions**: Version ranges are owned by [pyproject.toml](../../../../pyproject.toml)
  and lock files; older versions may be pinned while newer versions use compatible ranges.
- **Authority**: Python compatibility is defined in
  [Python portability authority][config-python-portability-authority-config]; dependency versions
  are defined in [pyproject.toml](../../../../pyproject.toml) and lock files;
  [tox.ini](../../../../tox.ini) is a matrix projection.
- **Dependency reuse**: Extensions should remain dependency-free; optional adapters may reuse
  existing helper libs in extensions only.

---

## Decision

**Selected Approach**: Provide opt-in Result combinator modules with explicit, non-alias combinators
only.

### Key Properties Coverage

| Invariant             | How the design guarantees it             |
| --------------------- | ---------------------------------------- |
| Semantic preservation | Extensions defined via core combinators  |
| No implicit boundary  | No exception capture or truthiness added |
| Metadata consistency  | Extensions must preserve metadata rules  |

### Key Object Mapping - Authority

| Component         | Data Structure                                                                                                                                                                                                                         | Rationale                       |
| ----------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------- |
| Result extensions | Pure functions                                                                                                                                                                                                                         | Optional ergonomics, no state   |
| Extension modules | [`di_effect_core.result.combinators`](../../../../packages/di-effect-core/src/di_effect_core/result/combinators.py), [`di_effect_core.result.inspectors`](../../../../packages/di-effect-core/src/di_effect_core/result/inspectors.py) | Avoids core namespace pollution |

### Extension API Surface - Authority

- **Value extraction**: `map_or`, `map_or_else`.
- **Applicative helpers**: `apply`, `zip`, `zip_with`.
- **Structural helpers**: `swap` (only when Success value is an Exception).
- **Validation helpers**: `ensure` (predicate + error factory; exact, no capture).
- **Inspection helpers**: `inspect_success`, `inspect_failure` (side effects only; exceptions
  propagate).

**Notes**:

- Extensions are explicit imports; no short aliases or synonym overloads.
- All helpers are definable from core combinators and must not catch exceptions.
- Metadata follows core merge rules; multi-result helpers merge tracing and audit metadata
  right-biased.

---

## Rationale

### Put all conveniences in core

- **Strengths**: One surface, fewer imports.
- **Constraints**: Increases cognitive load and blurs the explicit boundary contract.

### Separate extension module - Selected

- **Strengths**: Preserves core clarity while enabling ergonomics under the relevant scope.
- **Constraints**: Requires users to opt-in and learn a second namespace.

### Provide returns-style aliases

- **Strengths**: Easier migration from returns.
- **Constraints**: Adds synonym overloads and reduces readability in enterprise reviews.

---

## Selection Guidance

### Decision Tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Need Result help]) --> Q1{Core semantics?}
 Q1 -->|Yes| Core[Use ADR-023 API]
 Q1 -->|No| Q2{New semantics?}
 Q2 -->|Yes| Reject["No add; new ADR"]
 Q2 -->|No| Ext[Add to extensions]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class Core,Ext,Reject step
 class Q1,Q2 decision
 class Start terminal
```

### Derivation Steps - From Invariants to Design

1. Semantic invariant -> extensions defined by core combinators only.
1. Behavioral invariant -> no implicit capture or truthiness.
1. Enterprise usability -> explicit names, no synonym overloads.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Result Core"]
 direction TB
 C1["Success/Failure"]:::core
 C2["Core combinators"]:::core
 C1 --- C2
 end
 subgraph Ext["Extensions"]
 direction TB
 E1["map_or / map_orE"]:::boundary
 E2["apply/zip/swap/ins"]:::boundary
 E1 --- E2
 end
 subgraph User["User layer"]
 direction TB
 U1["Domain code"]:::user
 U2["Adapters"]:::user
 U1 --- U2
 end
 Core --> Ext --> User
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
 style Core fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
 style Ext fill:#f5f3ff,stroke:#e9d5ff,stroke-width:1px,color:#0f172a
 style User fill:#f8fafc,stroke:#e2e8f0,stroke-width:1px,color:#0f172a
```

**Isolation Mechanism**: Extensions are opt-in and must not expand core semantics.

---

## Impact Assessment

### Advantages

- **Clarity**: Core API remains minimal and explicit.
- **Ergonomics**: Teams can opt-in to convenience helpers without policy drift.
- **Auditability**: Explicit names avoid alias confusion in reviews.

### Risks and Mitigations

| Risk                  | Impact                          | Level  | Mitigation                                |
| --------------------- | ------------------------------- | ------ | ----------------------------------------- |
| Surface fragmentation | Inconsistent usage across teams | Medium | Document and recommend core-only defaults |
| Extension drift       | New semantics creep in          | Medium | Require ADR update for new helpers        |

---

## Alternatives

| Option                   | Assessment                           | Conclusion  |
| ------------------------ | ------------------------------------ | ----------- |
| All conveniences in core | Higher cognitive load, less explicit | Not adopted |
| returns-style aliases    | Adds synonyms, lowers readability    | Not adopted |

---

## References

- **[ADR-023](adr-023-result-type-definition.md)**: Result core definition and boundaries
- **[ADR-009](adr-009-type-variable-management.md)**: TypeVar governance and naming

---

## Appendix

### Design Prototypes - Representative Examples

```python
from typing import Callable, Tuple, TypeVar
from di_effect_core.runtime.maps.backend import MapBackend

# Result, Success, Failure are defined in the core Result module (ADR-023).
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success, Failure

from di_effect_core.types import E, T

F = TypeVar("F", bound=Exception)
U = TypeVar("U")
V = TypeVar("V")


def _merge(
    left: MapBackend[str, object], right: MapBackend[str, object]
) -> MapBackend[str, object]:
    return left.update(right)


def _merge_meta(
    left: Result[E, T],
    right: Result[E, U],
) -> Tuple[MapBackend[str, object], MapBackend[str, object]]:
    tracing = _merge(left.tracing_context, right.tracing_context)
    audit = _merge(left.audit_metadata, right.audit_metadata)
    return tracing, audit


def map_or(result: Result[E, T], default: U, f: Callable[[T], U]) -> U:
    if isinstance(result, Success):
        return f(result.value)
    return default


def map_or_else(
    result: Result[E, T],
    default: Callable[[], U],
    f: Callable[[T], U],
) -> U:
    if isinstance(result, Success):
        return f(result.value)
    return default()


def apply(
    func_result: Result[E, Callable[[T], U]],
    value_result: Result[E, T],
) -> Result[E, U]:
    if isinstance(func_result, Failure):
        return func_result
    if isinstance(value_result, Failure):
        tracing = _merge(func_result.tracing_context, value_result.tracing_context)
        audit = _merge(func_result.audit_metadata, value_result.audit_metadata)
        return Failure(
            value_result.error, tracing_context=tracing, audit_metadata=audit
        )
    tracing, audit = _merge_meta(func_result, value_result)
    return Success(
        func_result.value(value_result.value),
        tracing_context=tracing,
        audit_metadata=audit,
    )
```

Continued (zip/ensure/inspect):

```python
from typing import Callable, Tuple, TypeVar, cast
from di_effect_core.runtime.maps.backend import MapBackend

# Result, Success, Failure are defined in the core Result module (ADR-023).
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Success, Failure

from di_effect_core.types import E, T

F = TypeVar("F", bound=Exception)
U = TypeVar("U")
V = TypeVar("V")


def _merge(
    left: MapBackend[str, object], right: MapBackend[str, object]
) -> MapBackend[str, object]:
    return left.update(right)


def _merge_meta(
    left: Result[E, T],
    right: Result[E, U],
) -> Tuple[MapBackend[str, object], MapBackend[str, object]]:
    tracing = _merge(left.tracing_context, right.tracing_context)
    audit = _merge(left.audit_metadata, right.audit_metadata)
    return tracing, audit


def zip(left: Result[E, T], right: Result[E, U]) -> Result[E, Tuple[T, U]]:
    if isinstance(left, Failure):
        return left
    if isinstance(right, Failure):
        tracing = _merge(left.tracing_context, right.tracing_context)
        audit = _merge(left.audit_metadata, right.audit_metadata)
        return Failure(right.error, tracing_context=tracing, audit_metadata=audit)
    tracing, audit = _merge_meta(left, right)
    return Success(
        (left.value, right.value), tracing_context=tracing, audit_metadata=audit
    )


def zip_with(
    left: Result[E, T],
    right: Result[E, U],
    f: Callable[[T, U], V],
) -> Result[E, V]:
    zipped = zip(left, right)
    if isinstance(zipped, Failure):
        return cast(Result[E, V], zipped)
    return Success(
        f(*zipped.value),
        tracing_context=zipped.tracing_context,
        audit_metadata=zipped.audit_metadata,
    )


def swap(result: Result[E, F]) -> Result[F, E]:
    if isinstance(result, Success):
        return Failure(
            result.value,
            tracing_context=result.tracing_context,
            audit_metadata=result.audit_metadata,
        )
    return Success(
        result.error,
        tracing_context=result.tracing_context,
        audit_metadata=result.audit_metadata,
    )


def ensure(
    result: Result[E, T],
    predicate: Callable[[T], bool],
    error_factory: Callable[[T], F],
) -> Result[F, T]:
    if isinstance(result, Failure):
        return cast(Result[F, T], result)
    if predicate(result.value):
        return result
    return Failure(
        error_factory(result.value),
        tracing_context=result.tracing_context,
        audit_metadata=result.audit_metadata,
    )


def inspect_success(result: Result[E, T], f: Callable[[T], None]) -> Result[E, T]:
    if isinstance(result, Success):
        f(result.value)
        return result
    return result


def inspect_failure(result: Result[E, T], f: Callable[[E], None]) -> Result[E, T]:
    if isinstance(result, Failure):
        f(result.error)
        return result
    return result
```

Notes:

- `swap` is only valid when Success values are Exception instances; otherwise use explicit
  conversion.

### Performance and Test Results

No performance checks yet. Targets are defined in "Performance and Stability Targets".

### Other Notes

Extensions must not add new constructors or capture exceptions implicitly.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                   | Impact                                                             | Evidence                                                        |
| ------- | ---------- | ------------ | ------------------------------------------------- | ------------------------------------------------------------------ | --------------------------------------------------------------- |
| 1.5     | 2026-02-28 | Amended      | Doc maintenance: update Result import paths.      | Changes active ruling while preserving the decision identity.      | [References](#references) + [Decision](#decision)               |
| 1.4     | 2026-01-26 | Amended      | Promote to Accepted                               | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                 |
| 1.3     | 2026-01-26 | Amended      | Tighten swap type constraints and prototype notes | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                 |
| 1.0     | 2026-01-24 | Accepted     | Initial result extensions scope                   | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision) |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
