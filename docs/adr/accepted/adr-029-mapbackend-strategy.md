---
id: ADR-029-mapbackend-strategy
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-26
decision_version: 1.6
decision_changed: 2026-03-01
record_reviewed: 2026-05-13
summary: MapBackend Strategy and Diagnostics
supersedes:
superseded_by:
links:
---

# ADR-029: MapBackend Strategy and Diagnostics

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Decision Version**: 1.6
- **Decision Change Date**: 2026-03-01
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../packages/di-effect-core/README.md) / Core / map_backend
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines MapBackend selection, semantics, and diagnostics; compat
> boundary is defined in [ADR-032](adr-032-python-portability-boundary.md); immutability and version
> semantics are defined in [ADR-001](adr-001-immutability.md).
>
> **Ops Note**: Dependency ranges and extras are SSOT in
> [`pyproject.toml`](../../../pyproject.toml).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Use this ADR as the SSOT for MapBackend selection, semantics, and diagnostic payloads.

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
- [Compatibility Strategy](#compatibility-strategy)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Decision Change Ledger](#decision-change-ledger)

---

## Background

Core data structures use a map abstraction for high-frequency lookup and updates. Enterprise
environments require a fast backend when available, with a deterministic fallback when C extensions
are unavailable.

A single MapBackend policy avoids drift, ensures consistent semantics, and enables diagnostics that
detect backend differences across nodes.

---

## Problem Statement

**Core Question**: How should di-effect-core select and govern MapBackend implementations while
ensuring stable semantics and diagnostics across environments?

### First-Principles Requirements - Invariants

- **Semantic invariant**: Map operations are consistent across backends.
- **Behavioral invariant**: Backend selection is deterministic and process-wide.

#### Functional Requirements

- Auto-select a fast backend when available and fall back safely when not.
- Ensure consistent MapBackend semantics across backends.
- Expose backend selection diagnostics for observability.
- Keep selection logic minimal and cached.

#### Assumptions

- **Fast path**: `immutables.Map` is available when the `immutables` extra is installed with a
  compatible wheel.
- **Fallback**: the pyrsistent-backed MapBackend implementation is always available (core
  dependency).

#### Non-Goals

- Cross-process backend synchronization.
- Runtime hot-swapping of backend implementations.
- Exposing backend-specific APIs to user code.

#### Performance and Stability Targets

**Budget note**: Targets are centralized in [ADR Budget Targets](../../guides/perf/benchmarks.md).
This ADR defines which budgets apply.

---

## Constraints

- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][ref-10]; CI matrices and [tox.ini](../../../tox.ini) are
  projections.
- **Typing compatibility**: Prefer stdlib typing surfaces; use `typing_extensions` only when
  admitted by the Python portability authority for a missing typing surface; runtime backport
  wrappers are retired ([ADR-009](adr-009-type-variable-management.md)).
- **Dependency Policy**: `pyrsistent` is core; `immutables` is optional (extras `immutables`).
- **Python runtime boundary**: MapBackend selection lives in
  [`di_effect_core.runtime.maps.backend`][ref-1]
  ([ADR-032](adr-032-python-portability-boundary.md)).
- **Project Standard**: Use [`attrs.frozen`][ref-2] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs Mirror)][ref-3]).
- **Dependency reuse**: Prefer mature packages in [`pyproject.toml`](../../../pyproject.toml); avoid
  bespoke frameworks.
- **Dependency Versions**: Version ranges and extras SSOT in
  [pyproject.toml](../../../pyproject.toml).

**Continued**:

- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: MapBackend uses a unified interface with auto selection (immutables fast
path, pyrsistent fallback) and a strict semantics contract.

**Notes**:

- Selection logic is implemented in [`di_effect_core.runtime.maps.backend`][ref-4]
  ([ADR-032](adr-032-python-portability-boundary.md)).
- Core code imports the selector directly from `di_effect_core.runtime.maps.backend`.

### Key Properties Coverage

| Invariant            | How the design guarantees it                                                                 |
| -------------------- | -------------------------------------------------------------------------------------------- |
| Stable semantics     | Shared contract + parity tests ([ADR-029 appendix](adr-029-mapbackend-strategy/appendix.md)) |
| Deterministic choice | Cached selection per process ([Compatibility Strategy](#compatibility-strategy))             |

#### Key Object Mapping - SSOT

| Component      | Data Structure                 | Rationale                                |
| -------------- | ------------------------------ | ---------------------------------------- |
| MapBackend API | Protocol + Mapping interface   | Consistent map semantics across backends |
| Fast path      | `immutables.Map`               | High-performance HAMT map                |
| Fallback       | `pyrsistent`-backed MapBackend | Pure-Python deterministic fallback       |
| Diagnostics    | MapBackend payload             | Detect backend drift across nodes        |

#### MapBackend semantics contract (summary)

- `get(key, default)` returns the default when missing; `__getitem__` raises `KeyError`.
- `set` and `update` return new backend instances; originals stay unchanged.
- Iteration order is not guaranteed; `to_dict()` returns a shallow copy.
- Full contract and parity assertions: see the
  [ADR-029 appendix](adr-029-mapbackend-strategy/appendix.md).

---

## Rationale

### Single Backend Only

- **Strengths**: Simpler code and fewer tests.
- **Constraints**: C-extension availability makes it unreliable across environments.

#### Dual-path MapBackend - Selected

- **Strengths**: Performance where available, safe fallback where not.
- **Constraints**: Requires parity tests and explicit selection wiring.

---

## Selection Guidance

- Use [`map_backend()`][ref-5] for all core maps; never instantiate backend classes directly.
- Do not rely on iteration order; sort when deterministic output is needed.
- Use [`select_map_backend()`][ref-6] to pin a backend explicitly and pass the selection into
  [`map_backend()`][ref-7] / [`map_backend_info()`][ref-8]; global selection is removed.

### Derivation Steps - From Invariants to Design

1. Deterministic choice -> explicit selection per injector or call.
1. Semantics parity -> shared contract + property tests.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Compat["Compat"]
 direction TB
 API["Unified API"]:::core
 Fast["immutables"]:::boundary
 Slow["pyrsistent"]:::boundary
 API --> Fast
 API --> Slow
 end
 subgraph Core["di-effect-core"]
 direction TB
 Runtime["Core modules"]:::boundary
 end
 Runtime --> API
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
```

**Isolation Mechanism**: Core code depends on the canonical MapBackend selector; backend choice is
kept inside `di_effect_core.runtime.maps.backend`.

---

## Impact Assessment

### Advantages

- **Performance**: Fast path when available.
- **Portability**: Safe fallback for environments without C extensions.
- **Observability**: Backend diagnostics detect drift across nodes.

#### Risks and Mitigations

| Risk                       | Impact                                      | Level  | Mitigation                          |
| -------------------------- | ------------------------------------------- | ------ | ----------------------------------- |
| C extension unavailable    | Fast path unavailable or slower performance | High   | Auto fallback + CI wheel validation |
| Semantic drift             | Inconsistent behavior                       | Medium | Parity/property tests               |
| Backend drift across nodes | Performance variance                        | Medium | Diagnostics payload + startup logs  |

**Acceptance**: Implementation stage only.

1. Auto selection is cached and deterministic.
1. Parity tests cover MapBackend semantics.
1. Diagnostics payload is exposed in observability hooks.

---

## Compatibility Strategy

**Dual-path strategy**:

- **Fast path**: `immutables.Map` when installed via extras.
- **Fallback path**: the pyrsistent-backed MapBackend implementation when the C extension is
  unavailable.
- **Fail-fast rule**: `pyrsistent` and `pyrsistent.typing` are required; missing them is a hard
  error.
- **Unified interface**: `MapBackend` Protocol with consistent semantics
  ([ADR-029 appendix](adr-029-mapbackend-strategy/appendix.md)).
- **Selection rule**: Auto selection happens per call; explicit selection passed in to avoid global
  state.
- **Canonical location**: Selector implementation lives in
  [`di_effect_core.runtime.maps.backend`][ref-9]; callers import that owner directly.

---

## Alternatives

| Option             | Assessment                    | Conclusion  |
| ------------------ | ----------------------------- | ----------- |
| Always pyrsistent  | Slower hot-path performance   | Not adopted |
| Always immutables  | C-extension availability risk | Not adopted |
| Custom map backend | Higher maintenance cost       | Not adopted |

---

## References

- [ADR-001](adr-001-immutability.md): Immutability for core data structures
- [ADR-011](adr-011-observability-strategy.md): Observability strategy
- [ADR-012](adr-012-thread-safety.md): Thread safety strategy
- [ADR-027](adr-027-hook-contracts.md): Hook contracts and event taxonomy
- [ADR-032](adr-032-python-portability-boundary.md): Python portability boundary
- immutables: <https://github.com/MagicStack/immutables>
- pyrsistent: <https://pyrsistent.readthedocs.io/en/v0.21.0/>

---

## Appendix

See the [ADR-029 appendix](adr-029-mapbackend-strategy/appendix.md) for the selection sketch, full
semantics contract, diagnostics payload, and performance notes.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                                         | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | ----------------------------------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 1.6     | 2026-03-01 | Amended      | Move appendix content to appendix; add contract summary                 | Changes active ruling while preserving the decision identity.      | [Appendix](#appendix)                                                   |
| 1.5     | 2026-03-01 | Amended      | Add explicit backend selection and reset helpers                        | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                         |
| 1.4     | 2026-02-13 | Amended      | Require pyrsistent typing surface; missing deps fail fast               | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.3     | 2026-01-28 | Amended      | Rename python portability module to map_backend; remove backends naming | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.2     | 2026-01-26 | Amended      | Remove core re-export requirement                                       | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.1     | 2026-01-26 | Amended      | Add Python-portability boundary ownership and re-export                 | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.0     | 2026-01-26 | Accepted     | Initial version                                                         | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[ref-1]: ../../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py
[ref-10]: ../../../.config/tooling/repo/python_portability_authority.toml
[ref-2]: https://www.attrs.org/en/stable/api.html
[ref-3]: ../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
[ref-4]: ../../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py
[ref-5]: ../../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py
[ref-6]: ../../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py
[ref-7]: ../../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py
[ref-8]: ../../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py
[ref-9]: ../../../packages/di-effect-core/src/di_effect_core/runtime/maps/backend.py
