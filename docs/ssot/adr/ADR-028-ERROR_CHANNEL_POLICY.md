# ADR-028: Exception vs Result Error Channel Policy

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Updated**: 2026-01-26
- **Latest Version**: 1.0
- **Scope**: di-effect-core / Core / error boundary
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR defines the error channel policy for di-effect-core (exceptions vs Result); domain error modeling and external exception hierarchies are out of scope.
>
> **Ops Note**: Result semantics are SSOT in ADR-023; framework exceptions are SSOT in ADR-007.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Use this ADR as the single policy for error channel selection and boundary conversion.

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

di-effect-core uses both exceptions and Result. Without a single policy, different modules may treat the same failure differently, creating ambiguity in logs, tests, and operational dashboards.

Enterprise systems require explicit error channels for consistent handling, auditability, and observability. This policy centralizes those rules and prevents drift across modules.

______________________________________________________________________

## Problem Statement

**Core Question**: When should di-effect-core raise exceptions, and when should it return Result failures?

### First-Principles Requirements - Invariants

- **Boundary clarity**: Framework failures never enter the Result channel.
- **Explicit conversion**: Exception capture is explicit and localized to boundary APIs.

### Functional Requirements

- Classify framework vs business failures.
- Define conversion boundaries (`Injector.run`, Result Safe API).
- Keep error payloads safe for logging and observability.
- Prevent nested or dual-channel error returns.
- Require structured diagnostics for framework errors (key, path, suggestions, cycle detail).

### Assumptions

- **Framework errors**: DI configuration, registry, and optional dependency errors are framework failures.
- **Business errors**: Domain failures are represented in Result as values.

### Non-Goals

- Global exception wrapping or auto-recovery.
- Replacing user error models or domain error taxonomies.

### Performance and Stability Targets

**Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets). This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **Result Semantics**: Result core and Safe API are SSOT in ADR-023.
- **Exception Hierarchy**: Framework exceptions are SSOT in ADR-007.
- **Safe encoding**: Structured logs use ADR-026 safe encoding.
- **Hook safety**: Hook errors are swallowed (ADR-027).
- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in `tox.ini` `envlist` (see [tox.ini](../../../tox.ini)).
- **Backports**: Allowed; typing-only backports use `typing_extensions` (ADR-009); runtime gaps use ADR-008.
- **Project Standard**: Use `di_effect_compat.attrs.frozen` for simple value objects; no dataclasses (see [guidelines.md](../../rules/guidelines.md)).

**Continued**:

- **Dependency reuse**: Prefer mature packages in `pyproject.toml`; avoid bespoke frameworks.
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../pyproject.toml).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

______________________________________________________________________

## Decision

**Selected Approach**: Use exceptions for framework failures and Result failures for business/domain failures, with explicit conversion at defined boundaries only.

### Key Properties Coverage

| Invariant           | How the design guarantees it                |
| ------------------- | ------------------------------------------- |
| Boundary clarity    | Framework errors raise exceptions (ADR-007) |
| Explicit conversion | Only Safe APIs capture exceptions (ADR-023) |

### Error Channel Matrix - SSOT

| Scenario                                | Channel        | Notes                                     |
| --------------------------------------- | -------------- | ----------------------------------------- |
| DI misconfiguration (missing binding)   | Exception      | Raise `DependencyNotFoundError` (ADR-007) |
| Scope mismatch / version conflict       | Exception      | Raise `ContractError` (ADR-007)           |
| Optional dependency missing / mismatch  | Exception      | Raise `DependencyError` (ADR-025)         |
| Config validation failure               | Exception      | Raise config-specific `Error` (ADR-021)   |
| Domain/business validation failure      | Result Failure | Return `Result.failure` (ADR-023)         |
| User function throws (explicit capture) | Result Failure | Capture via `safe/attempt` (ADR-023)      |
| Hook or plugin failures                 | Swallowed      | Never propagate (ADR-027)                 |

**Notes**:

- `Injector.run` returns `Result[E, T]` for business errors and raises framework exceptions (ADR-004).
- Framework exceptions must inherit from `di_effect_core.exceptions.Error`.
- Result failures are values; exceptions are control flow only for framework errors.
- Framework error payloads must include key identity and resolution path when available.

______________________________________________________________________

## Rationale

### Exceptions only

- **Strengths**: Simple control flow.
- **Constraints**: Not composable; poor observability for expected failures.

### Result only

- **Strengths**: Uniform return type.
- **Constraints**: Hides framework failures and misconfiguration.

### Dual channel with explicit boundary - Selected

- **Strengths**: Clear separation, composability for business errors, fast failure for framework issues.
- **Constraints**: Requires strict discipline and documentation.

______________________________________________________________________

## Selection Guidance

### Decision Tree

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Failure]) --> Q1{Framework failure?}
 Q1 -->|Yes| A1[Raise Error]
 Q1 -->|No| Q2{Business failure?}
 Q2 -->|Yes| A2[Return Result.fail]
 Q2 -->|No| A3[Re-evaluate]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class A1,A2,A3 step
 class Q1,Q2 decision
 class Start terminal
```

### Derivation Steps - From Invariants to Design

1. Boundary clarity -> framework failures are exceptions.
1. Explicit conversion -> Safe APIs only.

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["di-effect-core"]
 direction TB
 Exc["Framework errs"]:::core
 Res["Result failures"]:::core
 end
 subgraph User["User layer"]
 direction TB
 Biz["Business errors"]:::user
 end
 Exc --> User
 Res --> Biz
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: Framework errors do not cross into Result; business errors do not raise exceptions by default.

______________________________________________________________________

## Impact Assessment

### Advantages

- **Consistency**: Single policy across modules.
- **Observability**: Errors are classified and safe-encoded uniformly.
- **Composability**: Business failures remain value-based.

### Risks and Mitigations

| Risk              | Impact                   | Level  | Mitigation                  |
| ----------------- | ------------------------ | ------ | --------------------------- |
| Misclassification | Wrong channel usage      | Medium | Review checklist + examples |
| Nested Results    | Confusing error handling | Medium | Explicit ban in ADR-004     |

**Acceptance**: Implementation stage only.

1. `Injector.run` never returns nested Results.
1. Framework exceptions inherit from `Error`.
1. Safe APIs are the only exception capture boundary.

______________________________________________________________________

## Alternatives

| Option                    | Assessment              | Conclusion  |
| ------------------------- | ----------------------- | ----------- |
| Exceptions for everything | Not composable          | Not adopted |
| Result for everything     | Hides framework failure | Not adopted |

______________________________________________________________________

## References

- **ADR-004**: Injector.run return semantics
- **ADR-007**: Exceptions implementation strategy
- **ADR-021**: Config adapter strategy
- **ADR-023**: Result type definition
- **ADR-025**: Optional dependencies
- **ADR-026**: Serde safe encoding contract
- **ADR-027**: Hook contracts and event taxonomy

______________________________________________________________________

## Appendix

### A. Design Prototypes - Representative Examples

```python
from di_effect_core.exceptions.missing import DependencyNotFoundError
from di_effect_core.injector.core import Injector
from di_effect_core.result.core import Result

class UserService:
    pass

injector = Injector()

# Framework error -> exception
try:
    injector.resolve(UserService)
except DependencyNotFoundError:
    raise

# Business error -> Result
def price_handler() -> Result[Exception, int]:
    return Result.failure(ValueError('invalid price'))
```

______________________________________________________________________

## Version History

| Version | Date       | Change          |
| ------- | ---------- | --------------- |
| 1.0     | 2026-01-26 | Initial version |
