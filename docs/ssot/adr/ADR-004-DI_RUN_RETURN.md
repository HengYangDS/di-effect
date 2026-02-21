# ADR-004: Injector.run Return Semantics

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Updated**: 2026-01-26
- **Latest Version**: 2.2
- **Scope**: di-effect-core / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR defines the return semantics and error boundary for Injector.run; it applies to di-effect-core.
>
> **Ops Note**: Result semantics are SSOT in ADR-023; framework exception hierarchy is defined in ADR-007.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Business failures return Result; framework failures raise exceptions.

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

DI execution needs a clear failure boundary: framework configuration errors should fail fast, while business failures should be modeled as values for composition.

A stable return type avoids nested wrappers and makes type checking predictable.

______________________________________________________________________

## Problem Statement

**Core Question**: What should Injector.run return, and how do we separate framework errors from business errors?

### First-Principles Requirements - Invariants

- **Boundary clarity**: Framework errors do not enter the Result channel.
- **Composability**: Business errors remain values in Result.

### Functional Requirements

- **Type safety**: Return types are statically checkable.
- **Single-layer result**: Avoid nested Result wrappers.
- **Operational clarity**: Framework exceptions are uniform and observable.
- **Async parity**: AsyncInjector.run returns an awaitable Result with the same boundary rules.

### Assumptions

- **Primary entrypoint**: `Injector.run` is the sync entrypoint; AsyncInjector handles async workflows.
- **Exception handling**: Callers can handle framework exceptions and do not need them in Result.
- **Result discipline**: Business errors are represented as Result failures, not raised.

### Non-Goals

- **Exception wrapping**: Framework exceptions are not wrapped into Result.
- **Multi-channel returns**: No nested Result or dual-return patterns.
- **Automatic recovery**: Injector.run does not retry or recover from framework errors.

### Performance and Stability Targets

**Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets). This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **Result Semantics**: Result[E, T] follows ADR-023; error channel policy follows ADR-028.
- **Exception Hierarchy**: Framework exceptions follow ADR-007.
- **TypeVar Policy**: Type variables follow ADR-009.
- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in `tox.ini` `envlist` (see [tox.ini](../../../tox.ini)).
- **Backports**: Allowed; typing-only backports use `typing_extensions` (ADR-009); runtime gaps use ADR-008.
- **Project Standard**: Use `di_effect_compat.attrs.frozen` for simple value objects; no dataclasses (see [guidelines.md](../../rules/guidelines.md)).
- **Observability**: Exceptions and Result logs use safe encoding (ADR-011, ADR-023).

**Continued**:

- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../pyproject.toml).
- **Dependency reuse**: Prefer stdlib/backports and packages listed in `pyproject.toml`; avoid bespoke wrappers.
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

______________________________________________________________________

## Decision

**Selected Approach**: Injector.run returns Result[E, T]; framework errors are raised as exceptions.

### Key Properties Coverage

| Invariant        | How the design guarantees it                        |
| ---------------- | --------------------------------------------------- |
| Boundary clarity | Framework errors are exceptions, not Failure values |
| Composability    | Business errors are Failure values in Result        |

### Key Object Mapping - SSOT

| Component        | Data Structure | Rationale                            |
| ---------------- | -------------- | ------------------------------------ |
| Injector.run     | Result[E, T]   | Single-layer return for composition  |
| Framework errors | Exceptions     | Immediate failure and clear boundary |

- **Notes**: Nested Result types are explicitly disallowed for Injector.run.
- **Notes**: AsyncInjector.run returns `Awaitable[Result[E, T]]` with identical boundary rules.

______________________________________________________________________

## Rationale

### Nested Result Return

- **Strengths**: Explicit separation of framework and business errors.
- **Constraints**: Double-wrapping and awkward unwrapping for callers.

### Single Result + Exceptions - Selected

- **Strengths**: Clear boundary and simple type signature.
- **Constraints**: Requires disciplined use of framework exception types.

______________________________________________________________________

## Selection Guidance

1. Business errors -> return Failure in Result.
1. Framework errors -> raise framework exception.
1. Do not wrap Result inside another Result.

### Derivation Steps - From Invariants to Design

1. Boundary clarity -> framework errors raise exceptions.
1. Composability -> business errors use Result[E, T].

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

**Isolation Mechanism**: Framework errors terminate at the core boundary; business errors cross the boundary as Result failures.

______________________________________________________________________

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
1. Framework exceptions inherit from `di_effect_core.exceptions.Error` (ADR-007).
1. AsyncInjector.run returns Awaitable\[Result[E, T]\] with no nested Result.

______________________________________________________________________

## Alternatives

| Option                                 | Assessment                  | Conclusion  |
| -------------------------------------- | --------------------------- | ----------- |
| Result\[FrameworkError, Result[E, T]\] | Too verbose and error-prone | Not adopted |
| Optional[T] + exceptions               | Loses error payload         | Not adopted |

______________________________________________________________________

## References

- **ADR-002**: Five-layer effect architecture
- **ADR-007**: Exceptions implementation strategy
- **ADR-009**: TypeVar management
- **ADR-023**: Result type definition
- **ADR-028**: Error channel policy

______________________________________________________________________

## Appendix

### A. Design Prototypes - Representative Examples

#### A1. Signature Sketch - Illustrative Only

```python
from typing import Any
from di_effect_core.exceptions.config import ConfigError
from di_effect_core.result.core import Result

def run(computation: Any, **overrides: Any) -> Any:
    # Returns Result[E, T]
    # Raises FrameworkError on configuration failures
    _ = overrides
    if computation is None:
        raise ConfigError('Missing computation', code='CFG_RUN_001')
    return Result.success(computation)
```

#### A2. Error Boundary Examples - Illustrative Only

```python
from typing import Any
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.exceptions.config import ConfigError
from di_effect_core.result.core import Result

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
    return Result.failure(ValueError('invalid price'))
```

Notes:

- Framework errors are raised, never wrapped as Failure.
- Business failures are encoded in Result and compose with Effect.

#### A3. Async Parity Sketch - Illustrative Only

```python
from typing import Any
async def run_with_async_injector(injector: Any, computation: Any) -> Any:
    result = await injector.run(computation)
    # Result boundary identical to sync path
    return result
```

______________________________________________________________________

## Version History

| Version | Date       | Change                                          |
| ------- | ---------- | ----------------------------------------------- |
| 2.2     | 2026-01-26 | Centralize ADR budget targets in BENCHMARK_SPEC |
| 1.0     | 2026-01-21 | Initial return strategy                         |
