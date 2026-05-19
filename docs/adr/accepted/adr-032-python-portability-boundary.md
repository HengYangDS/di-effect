---
id: ADR-032-python-portability-boundary
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-26
decision_version: 1.8
decision_changed: 2026-05-20
record_reviewed: 2026-05-20
summary: Python Portability Package Boundary
supersedes:
superseded_by:
links:
---

# ADR-032: Python Portability Package Boundary

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Decision Version**: 1.8
- **Decision Change Date**: 2026-05-20
- **Record Review Date**: 2026-05-20
- **Scope**: [di-effect-core](../../../packages/di-effect-core/README.md) / Global / Python 3.12+
  foundation boundary
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines the package boundary for runtime Python 3.12+ foundation
> services and backend selection; it does not change core semantics.
>
> **Ops Note**: Historical backport decisions are retained in
> [ADR-008](adr-008-backports-integration.md); active foundation package ownership is defined here;
> MapBackend strategy is defined in [ADR-029](adr-029-mapbackend-strategy.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Import runtime foundation utilities and backend selection from the
> `di-effect-foundation` package; core depends on `di-effect-foundation` directly.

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
- [Python Foundation Strategy](#python-foundation-strategy)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

di-effect-core now targets the Python 3.12 epoch. The active concern is no longer preserving
pre-3.12 runtime compatibility; it is keeping foundation services, stdlib affordances, and backend
selection centralized so runtime packages do not grow duplicate utility code.

The ecosystem also includes stdlib-like modules and extensions that should rely on the stable
`di-effect-foundation` package instead of duplicating fallback logic.

---

## Problem Statement

**Core Question**: How should the ecosystem centralize Python 3.12+ foundation services and backend
selection while keeping stable import paths and zero-overhead behavior?

### First-Principles Requirements - Invariants

- **Centralization**: Foundation and Python runtime utility logic lives in one package boundary.
- **Zero overhead**: Python 3.12+ paths must not pay extra compatibility wrapper costs.
- **Single authority**: Each governed Python-portability capability has exactly one canonical
  authority (`python_portability` or `stdlib_same_name`).

### Functional Requirements

- Move runtime foundation utilities and backend selection into a dedicated package.
- Use `di_effect_foundation` as the public import path for runtime foundation utilities and backend
  selection.
- Use stdlib names directly for stdlib capabilities such as `contextvars` and `graphlib`.
- For governed implementation surfaces, forbid second shared Python-portability implementations
  outside the registered canonical authority.
- Provide deterministic selection and diagnostics for backends.
- Keep version markers and dependency ranges in [`pyproject.toml`](../../../pyproject.toml).

### Assumptions

- A separate distribution [`di-effect-foundation`](../../../packages/di-effect-foundation/README.md)
  can be released alongside core.
- Core can depend on `di-effect-foundation` without adding an extra re-export layer.

### Non-Goals

- Bundling optional integrations or exporters in `di-effect-foundation`.
- Providing new runtime features beyond foundation utilities and backend selection.
- Replacing user-defined Python-version branches.

### Performance and Stability Targets

**Budget note**: Targets are centralized in [ADR Budget Targets](../../guides/perf/benchmarks.md).
This ADR defines which budgets apply.

---

## Constraints

- **Python epoch**: Python 3.12+; CI matrix SSOT in [`tox.ini`](../../../tox.ini) `envlist` (see
  [tox.ini](../../../tox.ini)).
- **Backports**: Not an active runtime compatibility boundary in the Python 3.12 epoch; typing-only
  helpers may use `typing_extensions` per [ADR-009](adr-009-type-variable-management.md).
- **Project Standard**: Use [`di_effect_foundation.runtime.attrs.frozen`][ref-1] (wrapper with
  capability-driven slots guard for Generic + slots) for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs Mirror)][ref-2]).
- **Dependency Versions**: Version ranges and markers are SSOT in
  [pyproject.toml](../../../pyproject.toml).
- **Dependency reuse**: Prefer stdlib and packages in [`pyproject.toml`](../../../pyproject.toml);
  no bespoke portability frameworks.
- **SSOT**: Foundation utility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Use
[`di-effect-foundation`](../../../packages/di-effect-foundation/README.md) as the SSOT for Python
3.12+ foundation utilities and backend selection; core depends on `di-effect-foundation` directly
and does not re-export.

### Key Properties Coverage

| Invariant        | How the design guarantees it                                 |
| ---------------- | ------------------------------------------------------------ |
| Centralization   | Foundation utilities/backends live in the foundation package |
| Zero overhead    | Stdlib paths used directly                                   |
| Single authority | Canonical authority and exceptions are tracked as policy     |

### Key Object Mapping - SSOT

| Component            | Location                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | Rationale                                |
| -------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------- |
| Foundation utilities | [`di_effect_foundation.runtime.attrs`](../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py), [`di_effect_foundation.runtime.cache`](../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/cache.py), [`di_effect_foundation.stdlib.contextlib`](../../../packages/di-effect-foundation/src/di_effect_foundation/stdlib/contextlib.py), [`di_effect_foundation.stdlib.datetime`](../../../packages/di-effect-foundation/src/di_effect_foundation/stdlib/datetime.py), [`di_effect_foundation.runtime.dispatch`](../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/dispatch.py), [`di_effect_foundation.stdlib.pathlib`](../../../packages/di-effect-foundation/src/di_effect_foundation/stdlib/pathlib.py), [`di_effect_foundation.packaging.resources`](../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/resources.py), [`di_effect_foundation.stdlib.strings`](../../../packages/di-effect-foundation/src/di_effect_foundation/stdlib/strings.py), [`di_effect_foundation.packaging.toml`](../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/toml.py), [`di_effect_foundation.stdlib.zoneinfo`](../../../packages/di-effect-foundation/src/di_effect_foundation/stdlib/zoneinfo.py) | Consolidated stdlib/foundation helpers   |
| Metadata helpers     | [`di_effect_foundation.packaging.distribution`](../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/distribution.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | importlib.metadata/entry_points boundary |
| MapBackend selection | [`di_effect_foundation.runtime.map_backend`](../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/map_backend.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | Single backend selector                  |
| Attrs wrapper        | [`di_effect_foundation.runtime.attrs`](../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | Slots default to attrs; Generic guard    |
| Public import paths  | [`di_effect_foundation.<capability>`](../../../packages/di-effect-foundation/README.md) + [`di_effect_foundation.packaging.distribution`](../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/distribution.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | Single stable import paths               |
| Stdlib capabilities  | Direct stdlib import path                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | Avoid wrapper overhead                   |

**Notes**:

- `contextvars` and `graphlib` use the stdlib import path; no repo-owned compatibility wrapper is
  active in the Python 3.12 epoch.
- Core modules import Python-portability symbols directly from `di_effect_foundation` to avoid
  indirection.
- Governed implementation surfaces must not add second shared Python-portability implementations,
  wrapper exceptions, or repo-local Python portability authorities.
- `stdlib_same_name` is reserved for same-name stdlib gaps only; repo-owned helpers are internal
  implementation detail, not Python portability authorities.

---

## Rationale

### In-Core Python Portability Only

- **Strengths**: Single package to install.
- **Constraints**: Harder to evolve foundation behavior separately; boundary drift across modules.

### Dedicated Foundation Package - Selected

- **Strengths**: Clear responsibility boundary and reduced duplication.
- **Constraints**: Requires packaging discipline and `di-effect-foundation` stability.

---

## Selection Guidance

- Import runtime foundation utilities from [`di_effect_foundation.runtime.attrs`][ref-3],
  [`di_effect_foundation.runtime.cache`][ref-4], [`di_effect_foundation.stdlib.contextlib`][ref-5],
  [`di_effect_foundation.stdlib.datetime`][ref-6], [`di_effect_foundation.runtime.dispatch`][ref-7],
  [`di_effect_foundation.stdlib.pathlib`][ref-8],
  [`di_effect_foundation.packaging.resources`][ref-9],
  [`di_effect_foundation.stdlib.strings`][ref-10], [`di_effect_foundation.packaging.toml`][ref-11],
  and [`di_effect_foundation.stdlib.zoneinfo`][ref-12]; import metadata helpers from
  [`di_effect_foundation.packaging.distribution`][ref-13] and backend selectors from
  [`di_effect_foundation.runtime.map_backend`][ref-14].
- Use [`di_effect_foundation.runtime.attrs.frozen`][ref-15] for value objects;
  `di-effect-foundation` guards Generic + slots when unsupported.
- Avoid direct imports of legacy backport packages.
- Treat `di-effect-foundation` as the SSOT for foundation utility policy; do not add ad-hoc version
  checks.
- If a foundation utility capability already has a canonical authority, call it directly instead of
  adding passthrough wrappers, duplicate fallback logic, or secondary branches.
- Register any new canonical authority in the tracked foundation utility policy before adding
  implementation code.
- Keep the `di_effect_foundation` package directory MECE: canonical public modules must map to
  tracked foundation utility authorities; do not add non-canonical temporary modules or exception
  channels.
- `asyncio.run` and `create_task` are stdlib capabilities in the active Python 3.12 epoch;
  `di-effect-foundation` does not add wrapper modules.

### Derivation Steps - From Invariants to Design

1. Centralization -> dedicated foundation package.
1. Zero overhead -> stdlib-first imports with no wrappers.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph PythonPortability["Foundation services"]
 direction TB
 Backports["Runtime foundation"]:::core
 Backend["MapBackend sel"]:::core
 end
 subgraph Core["di-effect-core"]
 direction TB
 Runtime["Core modules"]:::boundary
 end
 Runtime --> Backports
 Runtime --> Backend
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
```

**Isolation Mechanism**: `di-effect-foundation` owns runtime foundation utilities/backends; core
depends on `di-effect-foundation` directly.

---

## Impact Assessment

### Advantages

- **SSOT**: Single place for Python foundation utility policy.
- **Stability**: `di-effect-foundation` provides stable import paths without extra core surface
  area.

### Risks and Mitigations

| Risk                | Impact                | Level  | Mitigation                                     |
| ------------------- | --------------------- | ------ | ---------------------------------------------- |
| Split package drift | Inconsistent behavior | Medium | Shared CI matrix and contract tests            |
| Import confusion    | Incorrect module path | Low    | Documentation and direct import-path migration |

---

## Python Foundation Strategy

- **Primary path**: Use stdlib modules directly (no wrapper cost).
- **Fallback path**: No active pre-3.12 runtime compatibility fallback in the Python 3.12 epoch.
- **Fail-fast rule**: Required dependencies must raise explicit errors when missing; fallbacks are
  only for optional extras.
- **Backend selection**: Fast path when optional backends are available; fallback is always present
  when required deps are installed ([ADR-029](adr-029-mapbackend-strategy.md)).
- **Public import paths**:
  [`di_effect_foundation.<capability>`](../../../packages/di-effect-foundation/README.md) +
  [`di_effect_foundation.packaging.distribution`][ref-16]; core does not re-export.
- **Asyncio helpers**: Use stdlib `asyncio.run` and `asyncio.create_task` directly in the active
  Python 3.12 epoch.

---

## Alternatives

| Option                   | Assessment                       | Conclusion  |
| ------------------------ | -------------------------------- | ----------- |
| Keep portability in core | Blurs boundary and spreads logic | Not adopted |
| Ad-hoc version checks    | Drift and inconsistency          | Not adopted |

---

## References

- [ADR-008](adr-008-backports-integration.md): Backports integration
- [ADR-009](adr-009-type-variable-management.md): Type variable management
- [ADR-029](adr-029-mapbackend-strategy.md): MapBackend strategy and diagnostics

---

## Appendix

### Design Prototypes - Illustrative Only

```python
# di_effect_foundation/metadata.py
import importlib.metadata as metadata

entry_points = metadata.entry_points
PackageNotFoundError = metadata.PackageNotFoundError

__all__ = ["metadata", "entry_points", "PackageNotFoundError"]

# core module usage
from di_effect_foundation.packaging.distribution import metadata

current = metadata.version("di-effect-core")
```

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                                                                                                                      | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 1.8     | 2026-05-20 | Amended      | Switch the active portability package identity from compatibility support to the foundation package for the Python 3.12 epoch                        | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.7     | 2026-04-01 | Amended      | Add single-authority governance rule and tracked policy for canonical python portability capability ownership                                        | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                         |
| 1.6     | 2026-02-13 | Amended      | Add fail-fast rule for required Python-portability dependencies                                                                                      | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                         |
| 1.5     | 2026-01-28 | Amended      | Split backports into per-capability Python-portability modules                                                                                       | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.4     | 2026-01-28 | Amended      | Rename backend selector module to [`map_backend`](../../../packages/di-effect-compat/src/di_effect_compat/runtime/map_backend.py)                    | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.3     | 2026-01-28 | Amended      | Remove backports re-export shell; `di-effect-compat` surface defined                                                                                 | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.2     | 2026-01-28 | Amended      | Introduce capability-driven [`di_effect_compat.runtime.attrs`](../../../packages/di-effect-compat/src/di_effect_compat/runtime/attrs.py) slots guard | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.1     | 2026-01-26 | Amended      | Remove core re-export requirement                                                                                                                    | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.0     | 2026-01-26 | Accepted     | Initial version                                                                                                                                      | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[ref-1]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
[ref-10]: ../../../packages/di-effect-foundation/src/di_effect_foundation/stdlib/strings.py
[ref-11]: ../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/toml.py
[ref-12]: ../../../packages/di-effect-foundation/src/di_effect_foundation/stdlib/zoneinfo.py
[ref-13]: ../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/distribution.py
[ref-14]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/map_backend.py
[ref-15]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
[ref-16]: ../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/distribution.py
[ref-2]: ../../../rules/guidelines/context_rationale.md#attrs-reduce-boilerplate
[ref-3]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
[ref-4]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/cache.py
[ref-5]: ../../../packages/di-effect-foundation/src/di_effect_foundation/stdlib/contextlib.py
[ref-6]: ../../../packages/di-effect-foundation/src/di_effect_foundation/stdlib/datetime.py
[ref-7]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/dispatch.py
[ref-8]: ../../../packages/di-effect-foundation/src/di_effect_foundation/stdlib/pathlib.py
[ref-9]: ../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/resources.py
