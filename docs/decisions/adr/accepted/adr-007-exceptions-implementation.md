---
id: ADR-007-exceptions-implementation
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-21
decision_version: 3.1
decision_changed: 2026-01-26
record_reviewed: 2026-05-13
summary: Framework Exceptions Taxonomy
supersedes:
superseded_by:
links:
---

# ADR-007: Framework Exceptions Taxonomy

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Decision Version**: 3.1
- **Decision Change Date**: 2026-01-26
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines the framework exception base class and implementation
> policy; domain errors are out of scope; it applies to
> [di-effect-core](../../../../packages/di-effect-core/README.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Framework failures are exceptions; business failures use
> [Result](adr-023-result-type-definition.md) per [ADR-028](adr-028-error-channel-policy.md).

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

A coherent exception taxonomy drives consistent error codes, logging, and observability.
di-effect-core must own this behavior to avoid coupling to prior packages and to preserve
independent evolution across core modules.

Implementing a dedicated exception base inside di-effect-core ensures stable semantics for the
injector, backends, serde, and optional modules without relying on external implementations.

---

## Problem Statement

**Core Question**: Should di-effect-core implement its own exception hierarchy or depend on an
external implementation?

### First-Principles Requirements - Invariants

- **Consistency**: Framework errors share a common base and metadata shape.
- **Separation**: Framework errors are distinct from business errors.
- **Ownership**: Exception semantics are controlled by di-effect-core.

### Functional Requirements

- **Structured logging**: Exceptions must be safely serializable for logs.
- **Immutable context**: Error context is persistent and safe to merge.
- **Stable fingerprint**: Deduplication and metrics need a stable identifier.
- **Flat taxonomy**: Subclasses remain shallow and predictable.
- **Observability hooks**: Error lifecycle events are emitted via hooks.
- **Error codes**: Framework errors carry stable, searchable error codes.
- **Context limits**: Context size is bounded to avoid unbounded growth.

**Continued**:

- **DI diagnostics**: Error payloads include key, path, suggestions, and cycle detail when
  available.

### Assumptions

- **Immutable context**: Error context uses pyrsistent structures for safe merging.
- **Structured logs**: Observability pipeline reads structured fields (code, context, message).
- **Core ownership**: Framework errors live in
  [`di_effect_core.exceptions`][implementation-init-implementation].

### Non-Goals

- **Domain errors**: Business/domain exceptions are not standardized by this ADR.
- **Deep hierarchies**: No deep inheritance trees or mixin-heavy errors.
- **Localization**: Error translation and i18n are out of scope.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Result Boundary**: Error channel policy is defined in
  [ADR-028](adr-028-error-channel-policy.md); Result semantics in
  [ADR-023](adr-023-result-type-definition.md).
- **Observability**: Exceptions support structured output and hooks
  ([ADR-011](adr-011-observability-strategy.md)).
- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **Typing portability**: Use stdlib typing surfaces directly; future typing-backport use requires a
  new governed Python portability contract; runtime backport wrappers are retired.
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).
- **Implementation locality**: Exceptions are implemented in
  [`di_effect_core.exceptions`][implementation-init-implementation], not reused from other packages.
- **Dependency Policy**: Use [`attrs`][external-api] (attrs wrapper) and pyrsistent for immutable
  context; avoid unnecessary heavy dependencies in the error path.

**Continued**:

- **Dependency reuse**: Prefer mature packages in [`pyproject.toml`](../../../../pyproject.toml);
  avoid bespoke frameworks.
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../../pyproject.toml).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Implement [`di_effect_core.exceptions`][implementation-init-implementation]
with a core [`Error`][implementation-base-implementation] base class and a flat hierarchy of
framework-specific error subclasses.

### Key Properties Coverage

| Invariant   | How the design guarantees it                           |
| ----------- | ------------------------------------------------------ |
| Consistency | Single base exception contract                         |
| Separation  | Result errors and framework exceptions remain distinct |
| Ownership   | Core controls exception semantics and evolution        |

### Key Object Mapping - SSOT

| Component        | Data Structure                                                                                                  | Rationale                                     |
| ---------------- | --------------------------------------------------------------------------------------------------------------- | --------------------------------------------- |
| Base error       | [`di_effect_core.exceptions.Error`](../../../../packages/di-effect-core/src/di_effect_core/exceptions/base.py)  | Immutable context + structured logging        |
| Framework errors | Flat subclasses                                                                                                 | Predictable taxonomy without deep inheritance |
| Hook emission    | [`di_effect_core.hooks.core.HookManager`](../../../../packages/di-effect-core/src/di_effect_core/hooks/core.py) | Pluggable observability events                |

**Notes**:

- Error codes follow a stable prefix scheme (example: `DI-REG-001`) and remain immutable once
  published.
- Context merge is shallow, right-biased, and bounded by a max key count to keep logs predictable.
- Subclass depth is limited to 2 (Error -> category -> specific) to keep taxonomies flat.
- DI errors include structured fields: `key`, `key_type`, `path`, `registry_version`, `scope`,
  `cycle`, and `suggestions` when applicable.

---

## Rationale

### External Base Reuse

- **Strengths**: Lower initial implementation effort.
- **Constraints**: Coupling to prior packages and constrained evolution.

### Core Exception Implementation - Selected

- **Strengths**: Self-contained, stable contract, and clear ownership.
- **Constraints**: Requires ongoing maintenance and tests.

---

## Selection Guidance

- Use [`di_effect_core.exceptions.Error`][implementation-base-implementation] subclasses for
  framework and infrastructure failures.
- Use [Result](adr-023-result-type-definition.md) for business-domain errors and expected control
  flow.
- Keep error codes stable and context shallow for log-safe diagnostics.

### Decision Tree

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 Start([Error condition]) --> Q1{Domain error?}
 Q1 -->|Yes| A1["Use Result ADR-023"]
 Q1 -->|No| Q2{Framework failure?}
 Q2 -->|Yes| A2[Raise Error]
 Q2 -->|No| A3[Re-evaluate]
 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 classDef terminal fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
 class A1,A2,A3 step
 class Q1,Q2 decision
 class Result,Start terminal
```

### Derivation Steps - From Invariants to Design

1. Separation invariant -> business failures remain in Result, framework failures become exceptions.
1. Ownership and consistency -> define a core `Error` base in
   [`di_effect_core.exceptions`][implementation-init-implementation].
1. Observability requirements -> add stable error codes, immutable context, and hook emission.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Error["Error base"]:::core
 Catalog["Error subclasses"]:::core
 Hooks["Error hooks"]:::core
 Error --> Catalog
 Error --> Hooks
 end
 subgraph User["User layer"]
 direction TB
 Domain["Domain errors"]:::user
 Result["Result failures"]:::user
 end
 Catalog --> Result
 Domain --> Result
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef user fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a
```

**Isolation Mechanism**: Framework exceptions remain inside core; domain errors flow through Result.

---

## Impact Assessment

### Advantages

- **Unified semantics**: Consistent error payloads and logging.
- **Core ownership**: di-effect-core controls error behavior and evolution.

### Risks and Mitigations

| Risk                | Impact                     | Level  | Mitigation                       |
| ------------------- | -------------------------- | ------ | -------------------------------- |
| Maintenance burden  | More core code to support  | Medium | Contract tests and ADR updates   |
| Behavior divergence | Cross-module inconsistency | Low    | Shared base class and guidelines |

---

## Alternatives

| Option                            | Assessment                          | Conclusion  |
| --------------------------------- | ----------------------------------- | ----------- |
| Reuse external exception base     | Coupling and drift risk             | Not adopted |
| Minimal exceptions (strings only) | Poor observability and auditability | Not adopted |

---

## References

- **[ADR-004](adr-004-di-run-return.md)**: Injector.run return semantics
- **[ADR-011](adr-011-observability-strategy.md)**: Observability strategy
- **[ADR-027](adr-027-hook-contracts.md)**: Hook contracts and event taxonomy
- **[ADR-023](adr-023-result-type-definition.md)**: Result type definition
- **[ADR-028](adr-028-error-channel-policy.md)**: Error channel policy

---

## Appendix

### Design Prototypes - Representative Examples

#### Base Error Example - Illustrative Only

```python
from di_effect_core.exceptions.configuration.config import ConfigError


def validate_config(config: dict) -> None:
    if "dsn" not in config:
        raise ConfigError("Missing dsn", code="CFG001").with_context(section="database")
```

Notes:

- Framework errors are exceptions; business errors stay in Result.
- Error context remains immutable and safe for structured logging.

#### Error Base Sketch - Illustrative Only

```python
from typing import Mapping, Optional
from di_effect_core.runtime.maps.backend import map_backend


class Error(Exception):
    __slots__ = ("code", "context", "_message")

    def __init__(
        self, message: str, code: str, context: Optional[Mapping[str, object]] = None
    ) -> None:
        super().__init__(message)
        self._message = message
        self.code = code
        self.context = map_backend(context or {})

    def with_context(self, **data: object) -> "Error":
        merged = self.context.update(data)
        return self.__class__(self._message, code=self.code, context=merged)
```

Notes:

- Context is persistent and shallow; prefer small, stable keys.
- Error codes are stable identifiers for metrics and support playbooks.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                 | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | ----------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 3.1     | 2026-01-26 | Amended      | Centralize ADR budget targets in BENCHMARK_SPEC | Changes active ruling while preserving the decision identity.      | [Performance and Stability Targets](#performance-and-stability-targets) |
| 1.0     | 2026-01-21 | Accepted     | Initial reuse decision                          | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[implementation-base-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/exceptions/base.py
[implementation-init-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/exceptions/__init__.py
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
