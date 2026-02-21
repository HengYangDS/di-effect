# ADR-030: Dependency Key Identity Policy

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Updated**: 2026-01-26
- **Latest Version**: 1.1
- **Scope**: di-effect-core / Core / dependency identity
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR defines how dependencies are identified in the registry, graph, and injector; it does not define runtime behavior or business naming conventions.
>
> **Ops Note**: Graph export must include key metadata (ADR-018); error payloads include key diagnostics (ADR-007).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Use explicit key wrappers for identity; public APIs may accept bare Python types as shorthand for `TypeKey`. No implicit conversion between type and name keys.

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

Enterprise DI systems commonly mix type-based dependencies with named configuration entries. Without a strict identity policy, collisions and ambiguous lookups emerge, breaking reproducibility and auditability.

di-effect-core needs a single, explicit identity model that remains deterministic across codebases, supports both type and name use cases, and produces consistent diagnostics in logs and graph exports.

______________________________________________________________________

## Problem Statement

**Core Question**: How should di-effect-core define dependency identity so that type-based DI and name-based keys are explicit, deterministic, and collision-safe across the entire runtime?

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

**Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets). This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in `tox.ini` `envlist` (see [tox.ini](../../../tox.ini)).
- **Backports**: Allowed; typing-only backports use `typing_extensions` (ADR-009).
- **Project Standard**: Use `di_effect_compat.attrs.frozen` for simple value objects; no dataclasses (see [guidelines.md](../../rules/guidelines.md)).
- **Immutability**: Keys are immutable and hashable (ADR-001).
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../pyproject.toml).
- **Dependency reuse**: Prefer stdlib and packages in `pyproject.toml`; avoid bespoke identity frameworks.
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

______________________________________________________________________

## Decision

**Selected Approach**: Define `DepKey = TypeKey | NameKey` with explicit aliasing, deterministic normalization at API boundaries, and canonical string identity.

### Key Properties Coverage

| Invariant              | How the design guarantees it                                                    |
| ---------------------- | ------------------------------------------------------------------------------- |
| Deterministic identity | Explicit key wrappers with canonical identity                                   |
| Explicitness           | Deterministic normalization (type -> TypeKey); no implicit type/name conversion |

### Key Object Mapping - SSOT

| Component | Data Structure                                                | Rationale                         |
| --------- | ------------------------------------------------------------- | --------------------------------- |
| DepKey    | Union of TypeKey and NameKey                                  | Explicit key type boundary        |
| TypeKey   | di_effect_compat.attrs.frozen wrapper around `type`           | Stable, hashable identity         |
| NameKey   | di_effect_compat.attrs.frozen wrapper around canonical string | Stable, collision-safe names      |
| Path      | Tuple of segments -> NameKey                                  | Deterministic naming from paths   |
| Alias map | Map[DepKey, DepKey]                                           | Explicit bridge between key kinds |

**Notes**:

- `TypeKey` uses the type object as identity; canonical string is `module.qualname`.
- `NameKey` uses a canonical dot-separated string; case-sensitive and normalized to remove empty segments.
- `Path` is a sequence of name segments; `Path -> NameKey` is a pure function.
- Aliasing is explicit and stored in registry metadata; no auto-conversion between key kinds.
- Public APIs may accept bare Python types as shorthand for `TypeKey`; internal storage is always `DepKey`.

______________________________________________________________________

## Rationale

### Raw Types Only

- **Strengths**: Simple and fast for type-based DI.
- **Constraints**: No support for config or named dependencies; collisions for non-type resources.

### Raw Strings Only

- **Strengths**: Flexible and human-readable.
- **Constraints**: Loses type safety and weakens static tooling.

### Explicit Key Wrappers - Selected

- **Strengths**: Deterministic identity, explicit boundaries, safe bridging between type and name namespaces.
- **Constraints**: Slightly more verbose in user code.

______________________________________________________________________

## Selection Guidance

- Use `TypeKey` for type-based registrations and constructor injection.
- Use `NameKey` for configuration-driven or alias-based dependencies.
- Use `Path` when constructing hierarchical names; avoid manual string concatenation.
- Use alias mapping to bridge TypeKey and NameKey; never rely on implicit conversion.
- Bare Python types are allowed at API boundaries as shorthand for `TypeKey`; never pass raw strings where a `NameKey` is required.

### Derivation Steps - From Invariants to Design

1. Deterministic identity -> explicit key wrappers.
1. Explicitness -> deterministic normalization (type -> TypeKey) only; alias map for key bridging.

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

______________________________________________________________________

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

______________________________________________________________________

## Alternatives

| Option                           | Assessment                 | Conclusion  |
| -------------------------------- | -------------------------- | ----------- |
| Raw type keys only               | No named dependencies      | Not adopted |
| Raw string keys only             | Weak typing and collisions | Not adopted |
| Implicit type\<->name conversion | Hidden behavior and drift  | Not adopted |

______________________________________________________________________

## References

- **ADR-005**: Scope abstraction
- **ADR-007**: Exceptions implementation strategy
- **ADR-018**: Dependency graph export format
- **ADR-031**: Field capability absorption (no facade)
- **ADR-028**: Error channel policy
- **ADR-001**: Immutability for core data structures
- **ADR-009**: Type variable management

______________________________________________________________________

## Appendix

### A. Design Prototypes - Illustrative Only

```python
from typing import Tuple
from di_effect_compat.attrs import frozen, field

@frozen
class TypeKey:
    typ: type

    @property
    def kind(self) -> str:
        return 'type'

    @property
    def canonical(self) -> str:
        return f"{self.typ.__module__}.{self.typ.__qualname__}"

@frozen
class NameKey:
    canonical: str
    display: str = field(default=None)

    @property
    def kind(self) -> str:
        return 'name'

    def __attrs_post_init__(self) -> None:
        if self.display is None:
            object.__setattr__(self, 'display', self.canonical)

Path = Tuple[str, ...]

def normalize_path(path: Path) -> str:
    parts = [segment.strip() for segment in path if segment.strip()]
    return '.'.join(parts)

def name_key_from_path(path: Path) -> NameKey:
    canonical = normalize_path(path)
    return NameKey(canonical=canonical)
```

______________________________________________________________________

## Version History

| Version | Date       | Change                                                                                         |
| ------- | ---------- | ---------------------------------------------------------------------------------------------- |
| 1.1     | 2026-01-26 | Allow bare type shorthand at API boundaries; clarify normalization and key metadata properties |
| 1.0     | 2026-01-26 | Initial version                                                                                |
