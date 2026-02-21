# ADR-007: Framework Exceptions Taxonomy

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Updated**: 2026-01-26
- **Latest Version**: 3.1
- **Scope**: di-effect-core / Core
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR defines the framework exception base class and implementation policy; domain errors are out of scope; it applies to di-effect-core.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Framework failures are exceptions; business failures use Result (ADR-028, ADR-023).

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

A coherent exception taxonomy drives consistent error codes, logging, and observability. di-effect-core must own this behavior to avoid coupling to legacy packages and to preserve independent evolution across core modules.

Implementing a dedicated exception base inside di-effect-core ensures stable semantics for the injector, backends, serde, and optional modules without relying on external implementations.

______________________________________________________________________

## Problem Statement

**Core Question**: Should di-effect-core implement its own exception hierarchy or depend on an external implementation?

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

- **DI diagnostics**: Error payloads include key, path, suggestions, and cycle detail when available.

### Assumptions

- **Immutable context**: Error context uses pyrsistent structures for safe merging.
- **Structured logs**: Observability pipeline reads structured fields (code, context, message).
- **Core ownership**: Framework errors live in `di_effect_core.exceptions`.

### Non-Goals

- **Domain errors**: Business/domain exceptions are not standardized by this ADR.
- **Deep hierarchies**: No deep inheritance trees or mixin-heavy errors.
- **Localization**: Error translation and i18n are out of scope.

### Performance and Stability Targets

**Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets). This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **Result Boundary**: Error channel policy is defined in ADR-028; Result semantics in ADR-023.
- **Observability**: Exceptions support structured output and hooks (ADR-011).
- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in `tox.ini` `envlist` (see [tox.ini](../../../tox.ini)).
- **Backports**: Allowed; typing-only backports use `typing_extensions` (ADR-009).
- **Project Standard**: Use `di_effect_compat.attrs.frozen` for simple value objects; no dataclasses (see [guidelines.md](../../rules/guidelines.md)).
- **Implementation locality**: Exceptions are implemented in `di_effect_core.exceptions`, not reused from other packages.
- **Dependency Policy**: Use `di_effect_compat.attrs` (attrs wrapper) and pyrsistent for immutable context; avoid unnecessary heavy dependencies in the error path.

**Continued**:

- **Dependency reuse**: Prefer mature packages in `pyproject.toml`; avoid bespoke frameworks.
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../pyproject.toml).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

______________________________________________________________________

## Decision

**Selected Approach**: Implement `di_effect_core.exceptions` with a core `Error` base class and a flat hierarchy of framework-specific error subclasses.

### Key Properties Coverage

| Invariant   | How the design guarantees it                           |
| ----------- | ------------------------------------------------------ |
| Consistency | Single base exception contract                         |
| Separation  | Result errors and framework exceptions remain distinct |
| Ownership   | Core controls exception semantics and evolution        |

### Key Object Mapping - SSOT

| Component        | Data Structure                          | Rationale                                     |
| ---------------- | --------------------------------------- | --------------------------------------------- |
| Base error       | `di_effect_core.exceptions.Error`       | Immutable context + structured logging        |
| Framework errors | Flat subclasses                         | Predictable taxonomy without deep inheritance |
| Hook emission    | `di_effect_core.hooks.core.HookManager` | Pluggable observability events                |

**Notes**:

- Error codes follow a stable prefix scheme (example: `DI-REG-001`) and remain immutable once published.
- Context merge is shallow, right-biased, and bounded by a max key count to keep logs predictable.
- Subclass depth is limited to 2 (Error -> category -> specific) to keep taxonomies flat.
- DI errors include structured fields: `key`, `key_type`, `path`, `registry_version`, `scope`, `cycle`, and `suggestions` when applicable.

______________________________________________________________________

## Rationale

### External Base Reuse

- **Strengths**: Lower initial implementation effort.
- **Constraints**: Coupling to legacy packages and constrained evolution.

### Core Exception Implementation - Selected

- **Strengths**: Self-contained, stable contract, and clear ownership.
- **Constraints**: Requires ongoing maintenance and tests.

______________________________________________________________________

## Selection Guidance

- Use `di_effect_core.exceptions.Error` subclasses for framework and infrastructure failures.
- Use Result (ADR-023) for business-domain errors and expected control flow.
- Keep error codes stable and context shallow for log-safe diagnostics.

### Decision Tree

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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
1. Ownership and consistency -> define a core `Error` base in `di_effect_core.exceptions`.
1. Observability requirements -> add stable error codes, immutable context, and hook emission.

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

______________________________________________________________________

## Impact Assessment

### Advantages

- **Unified semantics**: Consistent error payloads and logging.
- **Core ownership**: di-effect-core controls error behavior and evolution.

### Risks and Mitigations

| Risk                | Impact                     | Level  | Mitigation                       |
| ------------------- | -------------------------- | ------ | -------------------------------- |
| Maintenance burden  | More core code to support  | Medium | Contract tests and ADR updates   |
| Behavior divergence | Cross-module inconsistency | Low    | Shared base class and guidelines |

______________________________________________________________________

## Alternatives

| Option                            | Assessment                          | Conclusion  |
| --------------------------------- | ----------------------------------- | ----------- |
| Reuse external exception base     | Coupling and drift risk             | Not adopted |
| Minimal exceptions (strings only) | Poor observability and auditability | Not adopted |

______________________________________________________________________

## References

- **ADR-004**: Injector.run return semantics
- **ADR-011**: Observability strategy
- **ADR-027**: Hook contracts and event taxonomy
- **ADR-023**: Result type definition
- **ADR-028**: Error channel policy

______________________________________________________________________

## Appendix

### A. Design Prototypes - Representative Examples

#### A1. Base Error Example - Illustrative Only

```python
from di_effect_core.exceptions.config import ConfigError

def validate_config(config: dict) -> None:
    if 'dsn' not in config:
        raise ConfigError('Missing dsn', code='CFG001').with_context(section='database')
```

Notes:

- Framework errors are exceptions; business errors stay in Result.
- Error context remains immutable and safe for structured logging.

#### A2. Error Base Sketch - Illustrative Only

```python
from typing import Mapping, Optional
from pyrsistent import pmap

class Error(Exception):
    __slots__ = ('code', 'context', '_message')

    def __init__(self, message: str, code: str, context: Optional[Mapping[str, object]] = None) -> None:
        super().__init__(message)
        self._message = message
        self.code = code
        self.context = pmap(context or {})

    def with_context(self, **data: object) -> 'Error':
        merged = self.context.update(data)
        return self.__class__(self._message, code=self.code, context=merged)
```

Notes:

- Context is persistent and shallow; prefer small, stable keys.
- Error codes are stable identifiers for metrics and support playbooks.

______________________________________________________________________

## Version History

| Version | Date       | Change                                          |
| ------- | ---------- | ----------------------------------------------- |
| 3.1     | 2026-01-26 | Centralize ADR budget targets in BENCHMARK_SPEC |
| 1.0     | 2026-01-21 | Initial reuse decision                          |
