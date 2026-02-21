# ADR-031: No-Facade Field Capability Absorption

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Updated**: 2026-01-26
- **Latest Version**: 2.0
- **Scope**: di-effect-core / Core / capability absorption
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR removes the Field facade from core and absorbs its capabilities into core contracts only; no new runtime layer is introduced.
>
> **Ops Note**: DepKey identity is defined in ADR-030; hook contracts are in ADR-027; graph export is in ADR-018.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Use Registry, DependencyGraph, and Injector directly; no facade is required.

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

Legacy designs used a Field metaphor to group registrations and observations. The current core already provides Registry, DependencyGraph, and Injector as the authoritative runtime. Keeping a facade duplicates semantics and violates SSOT/MECE.

The objective is to keep functionality while removing redundant runtime surfaces, accepting a breaking change to maximize clarity, testability, and long-term maintainability.

______________________________________________________________________

## Problem Statement

**Core Question**: How can di-effect-core preserve Field capabilities while removing the Field facade and keeping a single, explicit runtime surface?

### First-Principles Requirements - Invariants

- **Single runtime surface**: Core exposes one set of runtime contracts only.
- **Explicit identity**: Name and type keys are explicit (ADR-030).
- **Determinism**: Graph operations and resolution remain deterministic.

### Functional Requirements

- Support name-based dependency identity via NameKey and Path.
- Support explicit aliasing between name and type keys (no implicit conversion).
- Support graph edge operations explicitly on DependencyGraph.
- Preserve hook events and diagnostics for named registrations and graph operations.
- Keep convenience helpers as thin functions without new runtime types.

### Assumptions

- Breaking changes are accepted to remove redundancy.
- Any legacy naming or DSL wrappers can live outside core as optional extensions.

### Non-Goals

- A Field facade or metaphor layer in core.
- A parallel runtime or cache semantics distinct from core.
- Compatibility shims inside core.

### Performance and Stability Targets

**Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets). This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **Compatibility**: Python 3.6-3.13; CI matrix SSOT in `tox.ini` `envlist` (see [tox.ini](../../../tox.ini)).
- **DepKey identity**: Use DepKey wrappers (ADR-030).
- **Error policy**: Framework failures are exceptions; business failures use Result (ADR-028, ADR-023).
- **Hook contracts**: Use the same hook taxonomy and payloads (ADR-027).
- **Graph semantics**: DependencyGraph is authoritative (ADR-018).
- **Immutability**: Core data structures remain immutable (ADR-001).
- **Project Standard**: Use `di_effect_compat.attrs.frozen` for simple value objects; no dataclasses (see [guidelines.md](../../rules/guidelines.md)).

**Continued**:

- **Dependency reuse**: Prefer packages in `pyproject.toml`; no additional facade frameworks.
- **Dependency Versions**: Version ranges SSOT in [pyproject.toml](../../../pyproject.toml).
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

______________________________________________________________________

## Decision

**Selected Approach**: Remove the Field facade from core and absorb its capabilities directly into core contracts (Registry, DependencyGraph, Injector, DepKey).

### Key Properties Coverage

| Invariant              | How the design guarantees it                     |
| ---------------------- | ------------------------------------------------ |
| Single runtime surface | No facade layer; only core contracts             |
| Explicit identity      | NameKey and TypeKey only, with explicit aliasing |
| Determinism            | Graph operations remain pure and ordered         |

### Capability Mapping - SSOT

| Legacy capability     | Core contract             | Notes                            |
| --------------------- | ------------------------- | -------------------------------- |
| Named keys            | NameKey + Path            | Canonical dot-separated identity |
| Particles             | Registry registrations    | No wrapper type in core          |
| entangle              | DependencyGraph edge APIs | Explicit graph operations        |
| observe / observe_all | Injector resolve / run    | Direct calls, no facade          |

**Notes**:

- No new runtime types are introduced to emulate Field.
- Any legacy naming convenience belongs in extensions, not core.
- Named registrations and graph operations emit the same core hooks.

______________________________________________________________________

## Rationale

### Keep Facade

- **Strengths**: Familiar ergonomics for legacy usage.
- **Constraints**: Duplicates runtime surface and violates SSOT/MECE.

### Absorb Capabilities - Selected

- **Strengths**: Single authoritative API, clearer semantics, lower maintenance cost.
- **Constraints**: Breaking change for Field users; requires migration guidance.

______________________________________________________________________

## Selection Guidance

- Use Registry, DependencyGraph, and Injector directly.
- Use NameKey and Path for named dependencies; TypeKey for type-based DI.
- Use explicit alias mappings when bridging key kinds.
- Provide any legacy naming as optional extensions, never in core.

### Derivation Steps - From Invariants to Design

1. Single runtime surface -> remove facade layer.
1. Explicit identity -> DepKey wrappers only.
1. Determinism -> explicit graph APIs and ordered operations.

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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
 Legacy["Legacy adapters"]:::boundary
 end
 Legacy --> Registry
 Legacy --> Injector
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
```

**Isolation Mechanism**: Core exposes a single runtime surface; any legacy naming is extension-only.

______________________________________________________________________

## Impact Assessment

### Advantages

- **Clarity**: One runtime surface and one SSOT for DI semantics.
- **Testability**: Fewer layers and indirections in hot paths.
- **Maintainability**: Reduced duplication and drift risk.

### Risks and Mitigations

| Risk            | Impact                    | Level  | Mitigation                                      |
| --------------- | ------------------------- | ------ | ----------------------------------------------- |
| Breaking change | Legacy Field usage breaks | High   | Migration guide and optional extension adapters |
| User confusion  | Transition period         | Medium | Clear docs and updated examples                 |

______________________________________________________________________

## Alternatives

| Option             | Assessment                       | Conclusion  |
| ------------------ | -------------------------------- | ----------- |
| Keep facade        | Duplicate semantics and surfaces | Not adopted |
| Full Field runtime | Parallel system and drift        | Not adopted |

______________________________________________________________________

## References

- **ADR-001**: Immutability for core data structures
- **ADR-018**: Dependency graph export format
- **ADR-023**: Result type definition
- **ADR-027**: Hook contracts and event taxonomy
- **ADR-028**: Error channel policy
- **ADR-030**: Dependency key policy
- **ADR-020**: Enterprise architecture and ecosystem layout

______________________________________________________________________

## Appendix

### A. Migration Mapping - Illustrative Only

| Legacy name | Core replacement                      |
| ----------- | ------------------------------------- |
| Field       | Registry + DependencyGraph + Injector |
| Particle    | Registry.register(...) with DepKey    |
| entangle    | DependencyGraph.add_edge(...)         |
| observe     | Injector.resolve(...)                 |
| observe_all | Injector.run(...)                     |

Notes:

- Mapping is conceptual; no facade types exist in core.
- Any legacy naming convenience belongs in extensions.

______________________________________________________________________

## Version History

| Version | Date       | Change                                |
| ------- | ---------- | ------------------------------------- |
| 2.0     | 2026-01-26 | Absorb capabilities and remove facade |
| 1.0     | 2026-01-26 | Field facade integration (superseded) |
