---
id: ADR-028-error-channel-policy
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-26
decision_version: 1.1
decision_changed: 2026-02-28
record_reviewed: 2026-05-13
summary: Exception vs Result Error Channel Policy
supersedes:
superseded_by:
links:
---

# ADR-028: Exception vs Result Error Channel Policy

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Decision Version**: 1.1
- **Decision Change Date**: 2026-02-28
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core / error boundary
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines the error channel policy for di-effect-core (exceptions
> vs Result); domain error modeling and external exception hierarchies are out of scope.
>
> **Ops Note**: Result semantics are SSOT in [ADR-023](adr-023-result-type-definition.md); framework
> exceptions are SSOT in [ADR-007](adr-007-exceptions-implementation.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Use this ADR as the single policy for error channel selection and boundary conversion.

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

di-effect-core uses both exceptions and Result. Without a single policy, different modules may treat
the same failure differently, creating ambiguity in logs, tests, and operational dashboards.

Enterprise systems require explicit error channels for consistent handling, auditability, and
observability. This policy centralizes those rules and prevents drift across modules.

---

## Problem Statement

**Core Question**: When should di-effect-core raise exceptions, and when should it return Result
failures?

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

- **Framework errors**: DI configuration, registry, and optional dependency errors are framework
  failures.
- **Business errors**: Domain failures are represented in Result as values.

### Non-Goals

- Global exception wrapping or auto-recovery.
- Replacing user error models or domain error taxonomies.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Result Semantics**: Result core and Safe API are SSOT in
  [ADR-023](adr-023-result-type-definition.md).
- **Exception Hierarchy**: Framework exceptions are SSOT in
  [ADR-007](adr-007-exceptions-implementation.md).
- **Safe encoding**: Structured logs use [ADR-026](adr-026-serialization-strategy.md) safe encoding.
- **Hook safety**: Hook errors are swallowed ([ADR-027](adr-027-hook-contracts.md)).
- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Typing portability**: Use stdlib typing surfaces directly; future typing-backport use requires a
  new governed Python portability contract; runtime backport wrappers are retired.
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).

**Continued**:

- **Dependency reuse**: Prefer mature packages in [`pyproject.toml`](../../../../pyproject.toml);
  avoid bespoke frameworks.
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../../pyproject.toml).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Use exceptions for framework failures and Result failures for business/domain
failures, with explicit conversion at defined boundaries only.

### Key Properties Coverage

| Invariant           | How the design guarantees it                                                        |
| ------------------- | ----------------------------------------------------------------------------------- |
| Boundary clarity    | Framework errors raise exceptions ([ADR-007](adr-007-exceptions-implementation.md)) |
| Explicit conversion | Only Safe APIs capture exceptions ([ADR-023](adr-023-result-type-definition.md))    |

### Error Channel Matrix - SSOT

| Scenario                                | Channel        | Notes                                                                                                                                                                            |
| --------------------------------------- | -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| DI misconfiguration (missing binding)   | Exception      | Raise [`DependencyNotFoundError`](../../../../packages/di-effect-core/src/di_effect_core/exceptions/resolution/missing.py) ([ADR-007](adr-007-exceptions-implementation.md))     |
| Scope mismatch / version conflict       | Exception      | Raise [`ContractError`](../../../../packages/di-effect-core/src/di_effect_core/exceptions/configuration/violation.py) ([ADR-007](adr-007-exceptions-implementation.md))          |
| Optional dependency missing / mismatch  | Exception      | Raise [`DependencyError`](../../../../packages/di-effect-core/src/di_effect_core/exceptions/resolution/optional.py) ([ADR-025](adr-025-optional-dependencies.md))                |
| Config validation failure               | Exception      | Raise config-specific [`ConfigError`](../../../../packages/di-effect-core/src/di_effect_core/exceptions/configuration/config.py) ([ADR-021](adr-021-config-dsl-syntax-sugar.md)) |
| Domain/business validation failure      | Result Failure | Return [`Result.failure`](../../../../packages/di-effect-core/src/di_effect_core/result/base.py) ([ADR-023](adr-023-result-type-definition.md))                                  |
| User function throws (explicit capture) | Result Failure | Capture via [`attempt`](../../../../packages/di-effect-core/src/di_effect_core/result/safe.py) ([ADR-023](adr-023-result-type-definition.md))                                    |
| Hook or plugin failures                 | Swallowed      | Never propagate ([ADR-027](adr-027-hook-contracts.md))                                                                                                                           |

**Notes**:

- [`Injector.run`][implementation-core-implementation] returns `Result[E, T]` for business errors
  and raises framework exceptions ([ADR-004](adr-004-di-run-return.md)).
- Framework exceptions must inherit from
  [`di_effect_core.exceptions.Error`][implementation-base-implementation].
- Result failures are values; exceptions are control flow only for framework errors.
- Framework error payloads must include key identity and resolution path when available.

---

## Rationale

### Exceptions only

- **Strengths**: Simple control flow.
- **Constraints**: Not composable; poor observability for expected failures.

### Result only

- **Strengths**: Uniform return type.
- **Constraints**: Hides framework failures and misconfiguration.

### Dual channel with explicit boundary - Selected

- **Strengths**: Clear separation, composability for business errors, fast failure for framework
  issues.
- **Constraints**: Requires strict discipline and documentation.

---

## Selection Guidance

### Decision Tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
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

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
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

**Isolation Mechanism**: Framework errors do not cross into Result; business errors do not raise
exceptions by default.

---

## Impact Assessment

### Advantages

- **Consistency**: Single policy across modules.
- **Observability**: Errors are classified and safe-encoded uniformly.
- **Composability**: Business failures remain value-based.

### Risks and Mitigations

| Risk              | Impact                   | Level  | Mitigation                                          |
| ----------------- | ------------------------ | ------ | --------------------------------------------------- |
| Misclassification | Wrong channel usage      | Medium | Review checklist + examples                         |
| Nested Results    | Confusing error handling | Medium | Explicit ban in [ADR-004](adr-004-di-run-return.md) |

**Acceptance**: Implementation stage only.

1. `Injector.run` never returns nested Results.
1. Framework exceptions inherit from `Error`.
1. Safe APIs are the only exception capture boundary.

---

## Alternatives

| Option                    | Assessment              | Conclusion  |
| ------------------------- | ----------------------- | ----------- |
| Exceptions for everything | Not composable          | Not adopted |
| Result for everything     | Hides framework failure | Not adopted |

---

## References

- [ADR-004](adr-004-di-run-return.md): Injector.run return semantics
- [ADR-007](adr-007-exceptions-implementation.md): Exceptions implementation strategy
- [ADR-021](adr-021-config-dsl-syntax-sugar.md): Config adapter strategy
- [ADR-023](adr-023-result-type-definition.md): Result type definition
- [ADR-025](adr-025-optional-dependencies.md): Optional dependencies
- [ADR-026](adr-026-serialization-strategy.md): Serde safe encoding contract
- [ADR-027](adr-027-hook-contracts.md): Hook contracts and event taxonomy

---

## Appendix

### Design Prototypes - Representative Examples

```python
from di_effect_core.exceptions.resolution.missing import DependencyNotFoundError
from di_effect_core.injector.variants.core import Injector
from di_effect_core.result.base import Result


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
    return Result.failure(ValueError("invalid price"))
```

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                              | Impact                                                             | Evidence                                                        |
| ------- | ---------- | ------------ | -------------------------------------------- | ------------------------------------------------------------------ | --------------------------------------------------------------- |
| 1.1     | 2026-02-28 | Amended      | Doc maintenance: update Result import paths. | Changes active ruling while preserving the decision identity.      | [References](#references) + [Decision](#decision)               |
| 1.0     | 2026-01-26 | Accepted     | Initial version                              | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision) |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[implementation-base-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/exceptions/base.py
[implementation-core-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
