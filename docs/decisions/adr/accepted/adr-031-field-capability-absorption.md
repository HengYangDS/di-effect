---
id: ADR-031-field-capability-absorption
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-26
decision_version: 2.0
decision_changed: 2026-01-26
record_reviewed: 2026-05-13
summary: No-Facade Field Capability Absorption
supersedes:
superseded_by:
links:
---

# ADR-031: No-Facade Field Capability Absorption

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Decision Version**: 2.0
- **Decision Change Date**: 2026-01-26
- **Record Review Date**: 2026-05-13
- **Scope**: [di-effect-core](../../../../packages/di-effect-core/README.md) / Core / capability
  absorption
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR removes the Field facade from core and absorbs its capabilities
> into core contracts only; no new runtime layer is introduced.
>
> **Ops Note**: DepKey identity is defined in [ADR-030](adr-030-dependency-key-policy.md); hook
> contracts are in [ADR-027](adr-027-hook-contracts.md); graph export is in
> [ADR-018](adr-018-graph-persistence.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Use
> [`Registry`](../../../../packages/di-effect-core/src/di_effect_core/registry/core.py),
> [`DependencyGraph`][implementation-core-implementation], and
> [`Injector`][implementation-variants-implementation] directly; no facade is required.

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

Prior designs used a Field metaphor to group registrations and observations. The current core
already provides Registry, DependencyGraph, and Injector as the authoritative runtime. Keeping a
facade duplicates semantics and violates SSOT/MECE.

The objective is to keep functionality while removing redundant runtime surfaces, accepting a
breaking change to maximize clarity, testability, and long-term maintainability.

---

## Problem Statement

**Core Question**: How can di-effect-core preserve Field capabilities while removing the Field
facade and keeping a single, explicit runtime surface?

### First-Principles Requirements - Invariants

- **Single runtime surface**: Core exposes one set of runtime contracts only.
- **Explicit identity**: Name and type keys are explicit
  ([ADR-030](adr-030-dependency-key-policy.md)).
- **Determinism**: Graph operations and resolution remain deterministic.

### Functional Requirements

- Support name-based dependency identity via NameKey and Path.
- Support explicit aliasing between name and type keys (no implicit conversion).
- Support graph edge operations explicitly on DependencyGraph.
- Preserve hook events and diagnostics for named registrations and graph operations.
- Keep convenience helpers as thin functions without new runtime types.

### Assumptions

- Breaking changes are accepted to remove redundancy.
- Any prior naming or DSL wrappers can live outside core as optional extensions.

### Non-Goals

- A Field facade or metaphor layer in core.
- A parallel runtime or cache semantics distinct from core.
- Compatibility shims inside core.

### Performance and Stability Targets

**Budget note**: Targets are centralized in
[ADR Budget Targets](../../../guides/perf/benchmarks.md). This ADR defines which budgets apply.

---

## Constraints

- **Compatibility**: Python 3.12 runtime floor; Python 3.13/3.14 portability lanes in
  [Python portability authority][config-python-portability-authority-config]; CI matrices and
  [tox.ini](../../../../tox.ini) are projections.
- **DepKey identity**: Use DepKey wrappers ([ADR-030](adr-030-dependency-key-policy.md)).
- **Error policy**: Framework failures are exceptions; business failures use Result
  ([ADR-028](adr-028-error-channel-policy.md), [ADR-023](adr-023-result-type-definition.md)).
- **Hook contracts**: Use the same hook taxonomy and payloads
  ([ADR-027](adr-027-hook-contracts.md)).
- **Graph semantics**:
  [`DependencyGraph`](../../../../packages/di-effect-core/src/di_effect_core/graph/__init__.py) is
  authoritative ([ADR-018](adr-018-graph-persistence.md)).
- **Immutability**: Core data structures remain immutable ([ADR-001](adr-001-immutability.md)).
- **Project Standard**: Use [`attrs.frozen`][external-api] for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)][policy-context-rationale-attrs-reduce-boilerplate]).

**Continued**:

- **Dependency reuse**: Prefer packages in [`pyproject.toml`](../../../../pyproject.toml); no
  additional facade frameworks.
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../../pyproject.toml).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

---

## Decision

**Selected Approach**: Remove the Field facade from core and absorb its capabilities directly into
core contracts
([`Registry`](../../../../packages/di-effect-core/src/di_effect_core/registry/core.py),
[`DependencyGraph`][implementation-dependency-graph],
[`Injector`][implementation-variants-implementation],
[`DepKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py)).

### Key Properties Coverage

| Invariant              | How the design guarantees it                                                                                                                                                                               |
| ---------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Single runtime surface | No facade layer; only core contracts                                                                                                                                                                       |
| Explicit identity      | [`NameKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/__init__.py) and [`TypeKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/__init__.py) only, with explicit aliasing |
| Determinism            | Graph operations remain pure and ordered                                                                                                                                                                   |

### Capability Mapping - SSOT

| Prior capability      | Core contract                                                                                                | Notes                            |
| --------------------- | ------------------------------------------------------------------------------------------------------------ | -------------------------------- |
| Named keys            | [`NameKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) + Path                      | Canonical dot-separated identity |
| Particles             | [`Registry`](../../../../packages/di-effect-core/src/di_effect_core/registry/core.py) registrations          | No wrapper type in core          |
| entangle              | [`DependencyGraph`](../../../../packages/di-effect-core/src/di_effect_core/graph/core.py) edge APIs          | Explicit graph operations        |
| observe / observe_all | [`Injector`](../../../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py) resolve / run | Direct calls, no facade          |

**Notes**:

- No new runtime types are introduced to emulate Field.
- Any prior naming convenience belongs in extensions, not core.
- Named registrations and graph operations emit the same core hooks.

---

## Rationale

### Keep Facade

- **Strengths**: Familiar ergonomics for prior usage.
- **Constraints**: Duplicates runtime surface and violates SSOT/MECE.

### Absorb Capabilities - Selected

- **Strengths**: Single authoritative API, clearer semantics, lower maintenance cost.
- **Constraints**: Breaking change for Field users; requires migration guidance.

---

## Selection Guidance

- Use [`Registry`](../../../../packages/di-effect-core/src/di_effect_core/registry/core.py),
  [`DependencyGraph`][implementation-core-implementation], and
  [`Injector`][implementation-variants-implementation] directly.
- Use [`NameKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) and Path for
  named dependencies;
  [`TypeKey`](../../../../packages/di-effect-core/src/di_effect_core/keys/core.py) for type-based
  DI.
- Use explicit alias mappings when bridging key kinds.
- Provide any prior naming as optional extensions, never in core.

### Derivation Steps - From Invariants to Design

1. Single runtime surface -> remove facade layer.
1. Explicit identity -> DepKey wrappers only.
1. Determinism -> explicit graph APIs and ordered operations.

---

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 56.0, "padding": 12.0, "rankSpacing": 68.0}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Core["Core"]
 direction TB
 Registry["Registry"]:::core
 Graph["DependencyGraph"]:::core
 Injector["Injector"]:::core
 Keys["Dep/Name/Type key"]:::core
 Registry --> Graph
 Graph --> Injector
 Keys --> Registry
 Keys --> Graph
 Keys --> Injector
 end
 subgraph Extensions["Extensions"]
 direction TB
 Prior["Prior adapters"]:::boundary
 end
 Prior --> Registry
 Prior --> Injector
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
```

**Isolation Mechanism**: Core exposes a single runtime surface; any prior naming is extension-only.

---

## Impact Assessment

### Advantages

- **Clarity**: One runtime surface and one SSOT for DI semantics.
- **Testability**: Fewer layers and indirections in hot paths.
- **Maintainability**: Reduced duplication and drift risk.

### Risks and Mitigations

| Risk            | Impact                   | Level  | Mitigation                                      |
| --------------- | ------------------------ | ------ | ----------------------------------------------- |
| Breaking change | Prior Field usage breaks | High   | Migration guide and optional extension adapters |
| User confusion  | Transition period        | Medium | Clear docs and updated examples                 |

---

## Alternatives

| Option             | Assessment                       | Conclusion  |
| ------------------ | -------------------------------- | ----------- |
| Keep facade        | Duplicate semantics and surfaces | Not adopted |
| Full Field runtime | Parallel system and drift        | Not adopted |

---

## References

- [ADR-001](adr-001-immutability.md): Immutability for core data structures
- [ADR-018](adr-018-graph-persistence.md): Dependency graph export format
- [ADR-023](adr-023-result-type-definition.md): Result type definition
- [ADR-027](adr-027-hook-contracts.md): Hook contracts and event taxonomy
- [ADR-028](adr-028-error-channel-policy.md): Error channel policy
- [ADR-030](adr-030-dependency-key-policy.md): Dependency key policy
- [ADR-020](adr-020-enterprise-architecture.md): Enterprise architecture and ecosystem layout

---

## Appendix

### Migration Mapping - Illustrative Only

| Prior name  | Core replacement                      |
| ----------- | ------------------------------------- |
| Field       | Registry + DependencyGraph + Injector |
| Particle    | Registry.register(...) with DepKey    |
| entangle    | DependencyGraph.add_edge(...)         |
| observe     | Injector.resolve(...)                 |
| observe_all | Injector.run(...)                     |

Notes:

- Mapping is conceptual; no facade types exist in core.
- Any prior naming convenience belongs in extensions.

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                       | Impact                                                          | Evidence                                                                     |
| ------- | ---------- | ------------ | ------------------------------------- | --------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| 2.0     | 2026-01-26 | Amended      | Absorb capabilities and remove facade | Changes active ruling while preserving the decision identity.   | [Decision](#decision) + [Rationale](#rationale)                              |
| 1.0     | 2026-01-26 | Superseded   | Field facade integration (superseded) | Transfers current authority to the superseding decision record. | frontmatter supersession + [Decision Change Ledger](#decision-change-ledger) |

[config-python-portability-authority-config]: ../../../../.config/tooling/repo/python_portability_authority.toml
[external-api]: https://www.attrs.org/en/stable/api.html
[implementation-core-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/graph/core.py
[implementation-dependency-graph]: ../../../../packages/di-effect-core/src/di_effect_core/graph/core.py
[implementation-variants-implementation]: ../../../../packages/di-effect-core/src/di_effect_core/injector/variants/core.py
[policy-context-rationale-attrs-reduce-boilerplate]: ../../../../rules/guidelines/decision/context-rationale.md#attrs-reduce-boilerplate
