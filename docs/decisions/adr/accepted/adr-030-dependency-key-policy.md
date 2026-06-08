---
id: ADR-030-dependency-key-policy
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-26
decision_version: 1.1
decision_changed: 2026-01-26
record_reviewed: 2026-05-13
summary: Dependency Key Identity Policy
supersedes:
superseded_by:
links:
---

# ADR-030: Dependency Key Identity Policy

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Decision Version**: 1.1
- **Decision Change Date**: 2026-01-26
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core / dependency
  identity
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines how dependencies are identified in the registry, graph,
> and injector; it does not define runtime behavior or business naming conventions.
>
> **Ops Note**: Graph export must include key metadata ([ADR-018](adr-018-graph-persistence.md));
> error payloads include key diagnostics ([ADR-007](adr-007-exceptions-implementation.md)).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Use explicit key wrappers for identity; public APIs may accept bare Python types as
> shorthand for `TypeKey`. No implicit conversion between type and name keys.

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

Enterprise DI systems commonly mix type-based dependencies with named configuration entries. Without
a strict identity policy, collisions and ambiguous lookups emerge, breaking reproducibility and
auditability.

di-effect-core needs a single, explicit identity model that remains deterministic across codebases,
supports both type and name use cases, and produces consistent diagnostics in logs and graph
exports.

---

## Problem Statement

**Core Question**: How should di-effect-core define dependency identity so that type-based DI and
name-based keys are explicit, deterministic, and collision-safe across the entire runtime?

### First-Principles Requirements - Invariants

- **Deterministic identity**: The same dependency must resolve to the same key on every run.
- **Explicitness**: Key normalization is deterministic (type -> TypeKey only) and never heuristic.

### Functional Requirements

- Support type-based registration and resolution.
- Support name-based registration and resolution for configuration and aliases.
- Allow bare Python types as shorthand inputs to registration/resolve APIs, normalized to `TypeKey`.
- Provide a canonical, stable string form for observability, graph export, and error payloads.
- Provide explicit aliasing between key kinds when bridging type and name spaces.
- Preserve user-provided display names without affecting key identity.

### Assumptions

- **Type keys**: Python type objects are stable and hashable within a process.
- **Name keys**: Canonical names are case-sensitive and dot-separated.

### Non-Goals

- Automatic conversion between types and names.
- Inferring `NameKey` from parameter names or raw strings.
- Global, process-wide name registries shared across unrelated projects.
- Heuristic key guessing or auto-aliasing.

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
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).
- **Immutability**: Keys are immutable and hashable ([ADR-001](adr-001-immutability.md)).
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../../pyproject.toml).
- **Dependency reuse**: Prefer stdlib and packages in
  [`pyproject.toml`](../../../../pyproject.toml); avoid bespoke identity frameworks.
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Define `DepKey` as
[`TypeKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) |
[`NameKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) with explicit
aliasing, deterministic normalization at API boundaries, and canonical string identity.

### Key Properties Coverage

| Invariant              | How the design guarantees it                                                                                                                             |
| ---------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Deterministic identity | Explicit key wrappers with canonical identity                                                                                                            |
| Explicitness           | Deterministic normalization (type -> [`TypeKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py)); no implicit type/name conversion |

### Key Object Mapping - SSOT

| Component                                                                        | Data Structure                                                                                                                                                                 | Rationale                         |
| -------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------- |
| DepKey                                                                           | Union of [`TypeKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) and [`NameKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) | Explicit key type boundary        |
| [`TypeKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) | [`attrs.frozen`](https://www.attrs.org/en/stable/api.html) wrapper around `type`                                                                                               | Stable, hashable identity         |
| [`NameKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) | [`attrs.frozen`](https://www.attrs.org/en/stable/api.html) wrapper around canonical string                                                                                     | Stable, collision-safe names      |
| Path                                                                             | Tuple of segments -> NameKey                                                                                                                                                   | Deterministic naming from paths   |
| Alias map                                                                        | Map[DepKey, DepKey]                                                                                                                                                            | Explicit bridge between key kinds |

**Notes**:

- [`TypeKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) uses the type
  object as identity; canonical string is `module.qualname`.
- [`NameKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) uses a canonical
  dot-separated string; case-sensitive and normalized to remove empty segments.
- `Path` is a sequence of name segments; `Path -> NameKey` is a pure function.
- Aliasing is explicit and stored in registry metadata; no auto-conversion between key kinds.
- Public APIs may accept bare Python types as shorthand for
  [`TypeKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py); internal storage
  is always `DepKey`.

---

## Rationale

### Raw Types Only

- **Strengths**: Simple and fast for type-based DI.
- **Constraints**: No support for config or named dependencies; collisions for non-type resources.

### Raw Strings Only

- **Strengths**: Flexible and human-readable.
- **Constraints**: Loses type safety and weakens static tooling.

### Explicit Key Wrappers - Selected

- **Strengths**: Deterministic identity, explicit boundaries, safe bridging between type and name
  namespaces.
- **Constraints**: Slightly more verbose in user code.

---

## Selection Guidance

- Use [`TypeKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) for
  type-based registrations and constructor injection.
- Use [`NameKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) for
  configuration-driven or alias-based dependencies.
- Use `Path` when constructing hierarchical names; avoid manual string concatenation.
- Use alias mapping to bridge
  [`TypeKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) and
  [`NameKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py); never rely on
  implicit conversion.
- Bare Python types are allowed at API boundaries as shorthand for
  [`TypeKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py); never pass raw
  strings where a `NameKey` is required.

### Derivation Steps - From Invariants to Design

1. Deterministic identity -> explicit key wrappers.
1. Explicitness -> deterministic normalization (type -> TypeKey) only; alias map for key bridging.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 72.0, "padding": 14.0, "rankSpacing": 88.0}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 DepKey["DepKey"]:::core
 TypeKey["TypeKey"]:::core
 NameKey["NameKey"]:::core
 DepKey --> TypeKey
 DepKey --> NameKey
 end
 subgraph Runtime["Runtime"]
 direction TB
 Registry["Registry"]:::boundary
 Graph["DependencyGraph"]:::boundary
 Injector["Injector"]:::boundary
 end
 DepKey --> Registry
 DepKey --> Graph
 DepKey --> Injector
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
```

**Isolation Mechanism**: Keys are immutable wrappers; runtime modules depend only on DepKey.

---

## Impact Assessment

### Advantages

- **Deterministic identity**: Consistent DI resolution across modules and teams.
- **Auditability**: Clear key type metadata for logs and graph export.
- **Type safety + flexibility**: Supports both type-based and name-based registration.

### Risks and Mitigations

| Risk          | Impact                         | Level  | Mitigation                                |
| ------------- | ------------------------------ | ------ | ----------------------------------------- |
| Key confusion | Wrong key kind used            | Medium | Explicit constructors and naming guidance |
| Alias drift   | Hidden mapping inconsistencies | Medium | Centralized alias map with diagnostics    |

---

## Alternatives

| Option                           | Assessment                 | Conclusion  |
| -------------------------------- | -------------------------- | ----------- |
| Raw type keys only               | No named dependencies      | Not adopted |
| Raw string keys only             | Weak typing and collisions | Not adopted |
| Implicit type\<->name conversion | Hidden behavior and drift  | Not adopted |

---

## References

- [ADR-005](adr-005-scope-abstraction.md): Scope abstraction
- [ADR-007](adr-007-exceptions-implementation.md): Exceptions implementation strategy
- [ADR-018](adr-018-graph-persistence.md): Dependency graph export format
- [ADR-031](adr-031-field-capability-absorption.md): Field capability absorption (no facade)
- [ADR-028](adr-028-error-channel-policy.md): Error channel policy
- [ADR-001](adr-001-immutability.md): Immutability for core data structures
- [ADR-009](adr-009-type-variable-management.md): Type variable management

---

## Appendix

### Design Prototypes - Illustrative Only

```python
from typing import Tuple
from attrs import frozen, field


@frozen
class TypeKey:
    typ: type

    @property
    def kind(self) -> str:
        return "type"

    @property
    def canonical(self) -> str:
        return f"{self.typ.__module__}.{self.typ.__qualname__}"


@frozen
class NameKey:
    canonical: str
    display: str = field(default=None)

    @property
    def kind(self) -> str:
        return "name"

    def __attrs_post_init__(self) -> None:
        if self.display is None:
            object.__setattr__(self, "display", self.canonical)


Path = Tuple[str, ...]


def normalize_path(path: Path) -> str:
    parts = [segment.strip() for segment in path if segment.strip()]
    return ".".join(parts)


def name_key_from_path(path: Path) -> NameKey:
    canonical = normalize_path(path)
    return NameKey(canonical=canonical)
```

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                                                                | Impact                                                             | Evidence                                                        |
| ------- | ---------- | ------------ | ---------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ | --------------------------------------------------------------- |
| 1.1     | 2026-01-26 | Clarified    | Allow bare type shorthand at API boundaries; clarify normalization and key metadata properties | Narrows interpretation without expanding decision authority.       | frontmatter + [Decision Change Ledger](#decision-change-ledger) |
| 1.0     | 2026-01-26 | Accepted     | Initial version                                                                                | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision) |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
