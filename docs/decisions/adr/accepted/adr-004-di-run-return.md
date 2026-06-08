---
id: ADR-004-di-run-return
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-21
decision_version: 2.3
decision_changed: 2026-02-28
record_reviewed: 2026-05-13
summary: Injector.run Return Semantics
supersedes:
superseded_by:
links:
---

# ADR-004: Injector.run Return Semantics

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Decision Version**: 2.3
- **Decision Change Date**: 2026-02-28
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines the return semantics and error boundary for Injector.run;
> it applies to [di-effect-core](../../../../packages/di-effect-core/README.md).
>
> **Ops Note**: Result semantics are defined in [ADR-023](adr-023-result-type-definition.md);
> framework exception hierarchy is defined in [ADR-007](adr-007-exceptions-implementation.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Business failures return Result; framework failures raise exceptions.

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

DI execution needs a clear failure boundary: framework configuration errors should fail fast, while
business failures should be modeled as values for composition.

A stable return type avoids nested wrappers and makes type checking predictable.

---

## Problem Statement

**Core Question**: What should Injector.run return, and how do we separate framework errors from
business errors?

### First-Principles Requirements - Invariants

- **Boundary clarity**: Framework errors do not enter the Result channel.
- **Composability**: Business errors remain values in Result.

### Functional Requirements

- **Type safety**: Return types are statically checkable.
- **Single-layer result**: Avoid nested Result wrappers.
- **Operational clarity**: Framework exceptions are uniform and observable.
- **Async parity**: AsyncInjector.run returns an awaitable Result with the same boundary rules.

### Assumptions

- **Primary entrypoint**: `Injector.run` is the sync entrypoint; AsyncInjector handles async
  workflows.
- **Exception handling**: Callers can handle framework exceptions and do not need them in Result.
- **Result discipline**: Business errors are represented as Result failures, not raised.

### Non-Goals

- **Exception wrapping**: Framework exceptions are not wrapped into Result.
- **Multi-channel returns**: No nested Result or dual-return patterns.
- **Automatic recovery**: Injector.run does not retry or recover from framework errors.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Result Semantics**: Result[E, T] follows [ADR-023](adr-023-result-type-definition.md); error
  channel policy follows [ADR-028](adr-028-error-channel-policy.md).
- **Exception Hierarchy**: Framework exceptions follow
  [ADR-007](adr-007-exceptions-implementation.md).
- **TypeVar Policy**: Type variables follow [ADR-009](adr-009-type-variable-management.md).
- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Typing portability**: Use stdlib typing surfaces directly; future typing-backport use requires a
  new governed Python portability contract; runtime backport wrappers are retired.
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).
- **Observability**: Exceptions and Result logs use safe encoding
  ([ADR-011](adr-011-observability-strategy.md), [ADR-023](adr-023-result-type-definition.md)).

**Continued**:

- **Dependency Versions**: Version ranges are owned by [pyproject.toml](../../../../pyproject.toml).
- **Dependency reuse**: Prefer stdlib and admitted packages listed in
  [`pyproject.toml`](../../../../pyproject.toml); avoid bespoke wrappers.
- **Authority**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Injector.run returns Result[E, T]; framework errors are raised as exceptions.

### Key Properties Coverage

| Invariant        | How the design guarantees it                        |
| ---------------- | --------------------------------------------------- |
| Boundary clarity | Framework errors are exceptions, not Failure values |
| Composability    | Business errors are Failure values in Result        |

### Key Object Mapping - Authority

| Component        | Data Structure | Rationale                            |
| ---------------- | -------------- | ------------------------------------ |
| Injector.run     | Result[E, T]   | Single-layer return for composition  |
| Framework errors | Exceptions     | Immediate failure and clear boundary |

- **Notes**: Nested Result types are explicitly disallowed for Injector.run.
- **Notes**: AsyncInjector.run returns `Awaitable[Result[E, T]]` with identical boundary rules.

---

## Rationale

### Nested Result Return

- **Strengths**: Explicit separation of framework and business errors.
- **Constraints**: Double-wrapping and awkward unwrapping for callers.

### Single Result + Exceptions - Selected

- **Strengths**: Clear boundary and simple type signature.
- **Constraints**: Requires disciplined use of framework exception types.

---

## Selection Guidance

1. Business errors -> return Failure in Result.
1. Framework errors -> raise framework exception.
1. Do not wrap Result inside another Result.

### Derivation Steps - From Invariants to Design

1. Boundary clarity -> framework errors raise exceptions.
1. Composability -> business errors use Result[E, T].

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Injector["Injector.run"]:::core
 Result["Result[E, T]"]:::core
 Error["Framework Error"]:::core
 Injector --> Result
 Injector --> Error
 end
 subgraph User["User layer"]
 direction TB
 Computation["Computation"]:::user
 Business["Business Error"]:::user
 Computation --> Injector
 Result --> Business
 end
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: Framework errors terminate at the core boundary; business errors cross the
boundary as Result failures.

---

## Impact Assessment

### Advantages

- **Simple API**: Single Result return type.
- **Clear boundary**: Framework errors fail fast.
- **Type clarity**: Static type checkers can infer the return.

### Risks and Mitigations

| Risk                 | Impact               | Level  | Mitigation                              |
| -------------------- | -------------------- | ------ | --------------------------------------- |
| Boundary confusion   | Mixed error handling | Medium | Documentation and review checklist      |
| Misclassified errors | Incorrect channel    | Medium | Base exception hierarchy and lint rules |

**Acceptance**: Implementation stage only.

1. Injector.run never returns nested Result.
1. Framework exceptions inherit from
   [`di_effect_core.exceptions.Error`][implementation-base-implementation]
   ([ADR-007](adr-007-exceptions-implementation.md)).
1. AsyncInjector.run returns Awaitable\[Result[E, T]\] with no nested Result.

---

## Alternatives

| Option                                 | Assessment                  | Conclusion  |
| -------------------------------------- | --------------------------- | ----------- |
| Result\[FrameworkError, Result[E, T]\] | Too verbose and error-prone | Not adopted |
| Optional[T] + exceptions               | Loses error payload         | Not adopted |

---

## References

- **[ADR-002](adr-002-effect-five-layer.md)**: Five-layer effect architecture
- **[ADR-007](adr-007-exceptions-implementation.md)**: Exceptions implementation strategy
- **[ADR-009](adr-009-type-variable-management.md)**: TypeVar management
- **[ADR-023](adr-023-result-type-definition.md)**: Result type definition
- **[ADR-028](adr-028-error-channel-policy.md)**: Error channel policy

---

## Appendix

### Design Prototypes - Representative Examples

#### Signature Sketch - Illustrative Only

```python
from typing import Any
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_core.result.base import Result


def run(computation: Any, **overrides: Any) -> Any:
    # Returns Result[E, T]
    # Raises FrameworkError on configuration failures
    _ = overrides
    if computation is None:
        raise ConfigError("Missing computation", code="CFG_RUN_001")
    return Result.success(computation)
```

#### Error Boundary Examples - Illustrative Only

```python
from typing import Any
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_core.result.base import Result


def run_handler(injector: Any, computation: Any) -> Any:
    try:
        return injector.run(computation)
    except DependencyNotFoundError:
        # Framework error: misconfigured DI graph
        raise
    except ConfigError:
        # Framework error: invalid framework config
        raise


def domain_handler() -> Result[Exception, int]:
    # Business error stays in Result
    return Result.failure(ValueError("invalid price"))
```

Notes:

- Framework errors are raised, never wrapped as Failure.
- Business failures are encoded in Result and compose with Effect.

#### Async Parity Sketch - Illustrative Only

```python
from typing import Any


async def run_with_async_injector(injector: Any, computation: Any) -> Any:
    result = await injector.run(computation)
    # Result boundary identical to sync path
    return result
```

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                 | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | ----------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 2.3     | 2026-02-28 | Amended      | Doc maintenance: update Result import paths.    | Changes active ruling while preserving the decision identity.      | [References](#references) + [Decision](#decision)                       |
| 2.2     | 2026-01-26 | Amended      | Centralize ADR budget targets in BENCHMARK_SPEC | Changes active ruling while preserving the decision identity.      | [Performance and Stability Targets](#performance-and-stability-targets) |
| 1.0     | 2026-01-21 | Accepted     | Initial return strategy                         | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[implementation-base-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/exceptions/base.py
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
