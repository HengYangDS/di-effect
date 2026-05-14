---
id: ADR-032-python-portability-boundary
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-26
decision_version: 1.7
decision_changed: 2026-04-01
record_reviewed: 2026-05-13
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
- **Decision Version**: 1.7
- **Decision Change Date**: 2026-04-01
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../packages/di-effect-core/README.md) / Global / Python 3.6
  portability boundary
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines the package boundary for runtime Python 3.6 portability
> and backend selection; it does not change core semantics.
>
> **Ops Note**: Backport details are defined in [ADR-008](adr-008-backports-integration.md);
> MapBackend strategy is defined in [ADR-029](adr-029-mapbackend-strategy.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Import runtime backports and backend selection from the `di-effect-compat` package;
> core depends on `di-effect-compat` directly.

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
- [Python Portability Strategy](#python-portability-strategy)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

di-effect-core must support Python 3.6+ while minimizing conditional logic scattered across modules.
Backports and backend selection are cross-cutting concerns that benefit from a dedicated Python 3.6
portability boundary.

The ecosystem also includes stdlib-like modules and extensions that should rely on the stable
`di-effect-compat` package instead of duplicating fallback logic.

---

## Problem Statement

**Core Question**: How should the ecosystem centralize runtime backports and backend selection while
keeping stable import paths and zero-overhead behavior on modern Python?

### First-Principles Requirements - Invariants

- **Centralization**: Python portability logic lives in one package boundary.
- **Zero overhead**: Modern Python paths must not pay extra wrapper costs.
- **Single authority**: Each governed Python-portability capability has exactly one canonical
  authority (`python_portability` or `stdlib_same_name`).

### Functional Requirements

- Move runtime backports and backend selection into a dedicated package.
- Use `di_effect_compat` as the public import path for runtime backports and backend selection.
- Avoid wrapping stdlib-name backports (contextvars, graphlib) to keep import parity.
- For governed implementation surfaces, forbid second shared Python-portability implementations
  outside the registered canonical authority.
- Provide deterministic selection and diagnostics for backends.
- Keep version markers and dependency ranges in [`pyproject.toml`](../../../pyproject.toml).

### Assumptions

- A separate distribution [`di-effect-compat`](../../../packages/di-effect-compat/README.md) can be
  released alongside core.
- Core can depend on `di-effect-compat` without adding an extra re-export layer.

### Non-Goals

- Bundling optional integrations or exporters in `di-effect-compat`.
- Providing new runtime features beyond backports and backend selection.
- Replacing user-defined Python-version branches.

### Performance and Stability Targets

**Budget note**: Targets are centralized in [ADR Budget Targets](../../guides/perf/benchmarks.md).
This ADR defines which budgets apply.

---

## Constraints

- **Python portability**: Python 3.6+; CI matrix SSOT in [`tox.ini`](../../../tox.ini) `envlist`
  (see [tox.ini](../../../tox.ini)).
- **Backports**: Allowed; typing-only backports use `typing_extensions`
  ([ADR-009](adr-009-type-variable-management.md)).
- **Project Standard**: Use [`di_effect_compat.runtime.attrs.frozen`][ref-1] (wrapper with
  capability-driven slots guard for Generic + slots) for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs Mirror)][ref-2]).
- **Dependency Versions**: Version ranges and markers are SSOT in
  [pyproject.toml](../../../pyproject.toml).
- **Dependency reuse**: Prefer stdlib and packages in [`pyproject.toml`](../../../pyproject.toml);
  no bespoke portability frameworks.
- **SSOT**: Python portability and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Introduce [`di-effect-compat`](../../../packages/di-effect-compat/README.md)
as the SSOT for Python 3.6 runtime backports and backend selection; core depends on
`di-effect-compat` directly and does not re-export.

### Key Properties Coverage

| Invariant        | How the design guarantees it                              |
| ---------------- | --------------------------------------------------------- |
| Centralization   | Backports/backends live in the Python-portability package |
| Zero overhead    | Stdlib paths used directly when available                 |
| Single authority | Canonical authority and exceptions are tracked as policy  |

### Key Object Mapping - SSOT

| Component             | Location                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | Rationale                                |
| --------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------- |
| Runtime backports     | [`di_effect_compat.runtime.attrs`](../../../packages/di-effect-compat/src/di_effect_compat/runtime/attrs.py), [`di_effect_compat.runtime.cache`](../../../packages/di-effect-compat/src/di_effect_compat/runtime/cache.py), [`di_effect_compat.stdlib.contextlib`](../../../packages/di-effect-compat/src/di_effect_compat/stdlib/contextlib.py), [`di_effect_compat.stdlib.datetime`](../../../packages/di-effect-compat/src/di_effect_compat/stdlib/datetime.py), [`di_effect_compat.runtime.dispatch`](../../../packages/di-effect-compat/src/di_effect_compat/runtime/dispatch.py), [`di_effect_compat.stdlib.pathlib`](../../../packages/di-effect-compat/src/di_effect_compat/stdlib/pathlib.py), [`di_effect_compat.packaging.resources`](../../../packages/di-effect-compat/src/di_effect_compat/packaging/resources.py), [`di_effect_compat.stdlib.strings`](../../../packages/di-effect-compat/src/di_effect_compat/stdlib/strings.py), [`di_effect_compat.packaging.toml`](../../../packages/di-effect-compat/src/di_effect_compat/packaging/toml.py), [`di_effect_compat.stdlib.zoneinfo`](../../../packages/di-effect-compat/src/di_effect_compat/stdlib/zoneinfo.py) | Consolidated stdlib/backport helpers     |
| Metadata helpers      | [`di_effect_compat.packaging.distribution`](../../../packages/di-effect-compat/src/di_effect_compat/packaging/distribution.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | importlib.metadata/entry_points boundary |
| MapBackend selection  | [`di_effect_compat.runtime.map_backend`](../../../packages/di-effect-compat/src/di_effect_compat/runtime/map_backend.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | Single backend selector                  |
| Attrs wrapper         | [`di_effect_compat.runtime.attrs`](../../../packages/di-effect-compat/src/di_effect_compat/runtime/attrs.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | Slots default to attrs; Generic guard    |
| Public import paths   | [`di_effect_compat.<capability>`](../../../packages/di-effect-compat/README.md) + [`di_effect_compat.packaging.distribution`](../../../packages/di-effect-compat/src/di_effect_compat/packaging/distribution.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | Single stable import paths               |
| Stdlib-name backports | Direct stdlib import path                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | Avoid wrapper overhead                   |

**Notes**:

- `contextvars` and `graphlib` use the stdlib import path; backport packages provide the same module
  name on older Python.
- Core modules import Python-portability symbols directly from `di_effect_compat` to avoid
  indirection.
- Governed implementation surfaces must not add second shared Python-portability implementations,
  wrapper exceptions, or repo-local Python portability authorities.
- `stdlib_same_name` is reserved for same-name stdlib gaps only; repo-owned helpers are internal
  implementation detail, not Python portability authorities.

---

## Rationale

### In-Core Python Portability Only

- **Strengths**: Single package to install.
- **Constraints**: Harder to evolve Python-portability behavior separately; boundary drift across
  modules.

### Dedicated Python-Portability Package - Selected

- **Strengths**: Clear responsibility boundary and reduced duplication.
- **Constraints**: Requires packaging discipline and `di-effect-compat` stability.

---

## Selection Guidance

- Import runtime backports from [`di_effect_compat.runtime.attrs`][ref-3],
  [`di_effect_compat.runtime.cache`][ref-4], [`di_effect_compat.stdlib.contextlib`][ref-5],
  [`di_effect_compat.stdlib.datetime`][ref-6], [`di_effect_compat.runtime.dispatch`][ref-7],
  [`di_effect_compat.stdlib.pathlib`][ref-8], [`di_effect_compat.packaging.resources`][ref-9],
  [`di_effect_compat.stdlib.strings`][ref-10], [`di_effect_compat.packaging.toml`][ref-11], and
  [`di_effect_compat.stdlib.zoneinfo`][ref-12]; import metadata helpers from
  [`di_effect_compat.packaging.distribution`][ref-13] and backend selectors from
  [`di_effect_compat.runtime.map_backend`][ref-14].
- Use [`di_effect_compat.runtime.attrs.frozen`][ref-15] for value objects; `di-effect-compat` guards
  Generic + slots when unsupported.
- Avoid direct imports of backport packages unless the module name matches stdlib.
- Treat `di-effect-compat` as the SSOT for Python-portability policy; do not add ad-hoc version
  checks.
- If a python portability capability already has a canonical authority, call it directly instead of
  adding passthrough wrappers, duplicate fallback logic, or secondary branches.
- Register any new canonical authority in the tracked python-portability-authority policy before
  adding implementation code.
- Keep the `di_effect_compat` package directory MECE: canonical public modules must map to tracked
  python portability authorities; do not add non-canonical temporary modules or exception channels.
- For `asyncio.run`/`create_task` on Python 3.6, use repo-owned helpers per
  [ADR-008](adr-008-backports-integration.md); `di-effect-compat` does not add wrapper modules.

### Derivation Steps - From Invariants to Design

1. Centralization -> dedicated python portability package.
1. Zero overhead -> stdlib-first imports with no wrappers.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph PythonPortability["Python portability"]
 direction TB
 Backports["Runtime backports"]:::core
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

**Isolation Mechanism**: `di-effect-compat` owns runtime backports/backends; core depends on
`di-effect-compat` directly.

---

## Impact Assessment

### Advantages

- **SSOT**: Single place for Python-portability policy.
- **Stability**: `di-effect-compat` provides stable import paths without extra core surface area.

### Risks and Mitigations

| Risk                | Impact                | Level  | Mitigation                                     |
| ------------------- | --------------------- | ------ | ---------------------------------------------- |
| Split package drift | Inconsistent behavior | Medium | Shared CI matrix and contract tests            |
| Import confusion    | Incorrect module path | Low    | Documentation and direct import-path migration |

---

## Python Portability Strategy

- **Primary path**: Use stdlib modules when available (no wrapper cost).
- **Fallback path**: Use backport packages provided via [`pyproject.toml`](../../../pyproject.toml)
  markers.
- **Fail-fast rule**: Required dependencies must raise explicit errors when missing; fallbacks are
  only for optional extras.
- **Backend selection**: Fast path when optional backends are available; fallback is always present
  when required deps are installed ([ADR-029](adr-029-mapbackend-strategy.md)).
- **Public import paths**:
  [`di_effect_compat.<capability>`](../../../packages/di-effect-compat/README.md) +
  [`di_effect_compat.packaging.distribution`][ref-16]; core does not re-export.
- **Asyncio helpers**: For missing `asyncio.run`/`create_task` (3.6), use repo-owned helpers as
  documented in [ADR-008](adr-008-backports-integration.md).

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
# di_effect_compat/metadata.py
try:
    import importlib.metadata as metadata
except ImportError:  # Python < 3.8
    import importlib_metadata as metadata

entry_points = metadata.entry_points
PackageNotFoundError = metadata.PackageNotFoundError

__all__ = ["metadata", "entry_points", "PackageNotFoundError"]

# core module usage
from di_effect_compat.packaging.distribution import metadata

current = metadata.version("di-effect-core")
```

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                                                                                                                      | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 1.7     | 2026-04-01 | Amended      | Add single-authority governance rule and tracked policy for canonical python portability capability ownership                                        | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                         |
| 1.6     | 2026-02-13 | Amended      | Add fail-fast rule for required Python-portability dependencies                                                                                      | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                         |
| 1.5     | 2026-01-28 | Amended      | Split backports into per-capability Python-portability modules                                                                                       | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.4     | 2026-01-28 | Amended      | Rename backend selector module to [`map_backend`](../../../packages/di-effect-compat/src/di_effect_compat/runtime/map_backend.py)                    | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.3     | 2026-01-28 | Amended      | Remove backports re-export shell; `di-effect-compat` surface defined                                                                                 | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.2     | 2026-01-28 | Amended      | Introduce capability-driven [`di_effect_compat.runtime.attrs`](../../../packages/di-effect-compat/src/di_effect_compat/runtime/attrs.py) slots guard | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.1     | 2026-01-26 | Amended      | Remove core re-export requirement                                                                                                                    | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.0     | 2026-01-26 | Accepted     | Initial version                                                                                                                                      | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[ref-1]: ../../../packages/di-effect-compat/src/di_effect_compat/runtime/attrs.py
[ref-10]: ../../../packages/di-effect-compat/src/di_effect_compat/stdlib/strings.py
[ref-11]: ../../../packages/di-effect-compat/src/di_effect_compat/packaging/toml.py
[ref-12]: ../../../packages/di-effect-compat/src/di_effect_compat/stdlib/zoneinfo.py
[ref-13]: ../../../packages/di-effect-compat/src/di_effect_compat/packaging/distribution.py
[ref-14]: ../../../packages/di-effect-compat/src/di_effect_compat/runtime/map_backend.py
[ref-15]: ../../../packages/di-effect-compat/src/di_effect_compat/runtime/attrs.py
[ref-16]: ../../../packages/di-effect-compat/src/di_effect_compat/packaging/distribution.py
[ref-2]: ../../../rules/guidelines/context_rationale.md#attrs-reduce-boilerplate
[ref-3]: ../../../packages/di-effect-compat/src/di_effect_compat/runtime/attrs.py
[ref-4]: ../../../packages/di-effect-compat/src/di_effect_compat/runtime/cache.py
[ref-5]: ../../../packages/di-effect-compat/src/di_effect_compat/stdlib/contextlib.py
[ref-6]: ../../../packages/di-effect-compat/src/di_effect_compat/stdlib/datetime.py
[ref-7]: ../../../packages/di-effect-compat/src/di_effect_compat/runtime/dispatch.py
[ref-8]: ../../../packages/di-effect-compat/src/di_effect_compat/stdlib/pathlib.py
[ref-9]: ../../../packages/di-effect-compat/src/di_effect_compat/packaging/resources.py
