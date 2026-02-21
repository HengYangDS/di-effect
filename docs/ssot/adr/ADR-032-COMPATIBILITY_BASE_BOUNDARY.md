# ADR-032: Compatibility Package Boundary

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Updated**: 2026-02-13
- **Latest Version**: 1.6
- **Scope**: di-effect-core / Global / compatibility boundary
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR defines the package boundary for runtime compatibility and backend selection; it does not change core semantics.
>
> **Ops Note**: Backport details are defined in ADR-008; MapBackend strategy is defined in ADR-029.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Import runtime backports and backend selection from the compatibility package; core depends on compat directly.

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
- [Compatibility Strategy](#compatibility-strategy)
- [Alternatives](#alternatives)
- [References](#references)
- [Appendix](#appendix)
- [Version History](#version-history)

______________________________________________________________________

## Background

di-effect-core must support Python 3.6+ while minimizing conditional logic scattered across modules. Backports and backend selection are cross-cutting concerns that benefit from a dedicated compatibility boundary.

The ecosystem also includes stdlib-like modules and extensions that should rely on a stable compat package instead of duplicating fallback logic.

______________________________________________________________________

## Problem Statement

**Core Question**: How should the ecosystem centralize runtime backports and backend selection while keeping stable import paths and zero-overhead behavior on modern Python?

### First-Principles Requirements - Invariants

- **Centralization**: Compatibility logic lives in one package boundary.
- **Zero overhead**: Modern Python paths must not pay extra wrapper costs.

### Functional Requirements

- Move runtime backports and backend selection into a dedicated package.
- Use compat as the public import path for runtime backports and backend selection.
- Avoid wrapping stdlib-name backports (contextvars, graphlib) to keep import parity.
- Provide deterministic selection and diagnostics for backends.
- Keep version markers and dependency ranges in `pyproject.toml`.

### Assumptions

- A separate distribution `di-effect-compat` can be released alongside core.
- Core can depend on compat without adding an extra re-export layer.

### Non-Goals

- Bundling optional integrations or exporters in compat.
- Providing new runtime features beyond backports and backend selection.
- Replacing user-defined compatibility shims.

### Performance and Stability Targets

**Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets). This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **Compatibility**: Python 3.6+; CI matrix SSOT in `tox.ini` `envlist` (see [tox.ini](../../../tox.ini)).
- **Backports**: Allowed; typing-only backports use `typing_extensions` (ADR-009).
- **Project Standard**: Use `di_effect_compat.attrs.frozen` (wrapper with capability-driven slots guard for Generic + slots) for simple value objects; no dataclasses (see [guidelines.md](../../rules/guidelines.md)).
- **Dependency Versions**: Version ranges and markers are SSOT in [pyproject.toml](../../../pyproject.toml).
- **Dependency reuse**: Prefer stdlib and packages in `pyproject.toml`; no bespoke compat frameworks.
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

______________________________________________________________________

## Decision

**Selected Approach**: Introduce `di-effect-compat` as the SSOT for runtime backports and backend selection; core depends on compat directly and does not re-export.

### Key Properties Coverage

| Invariant      | How the design guarantees it              |
| -------------- | ----------------------------------------- |
| Centralization | Backports/backends live in compat package |
| Zero overhead  | Stdlib paths used directly when available |

### Key Object Mapping - SSOT

| Component             | Location                                                                     | Rationale                                |
| --------------------- | ---------------------------------------------------------------------------- | ---------------------------------------- |
| Runtime backports     | `di_effect_compat.{attrs,cache,contextlib,dispatch,resources,toml,zoneinfo}` | Consolidated stdlib/backport shims       |
| Metadata helpers      | `di_effect_compat.metadata`                                                  | importlib.metadata/entry_points boundary |
| MapBackend selection  | `di_effect_compat.map_backend`                                               | Single backend selector                  |
| Attrs wrapper         | `di_effect_compat.attrs`                                                     | Slots default to attrs; Generic guard    |
| Public import paths   | `di_effect_compat.<capability>` + `di_effect_compat.metadata`                | Single stable import paths               |
| Stdlib-name backports | Direct stdlib import path                                                    | Avoid wrapper overhead                   |

**Notes**:

- `contextvars` and `graphlib` use the stdlib import path; backport packages provide the same module name on older Python.
- Core modules import compat symbols directly from `di_effect_compat` to avoid indirection.

______________________________________________________________________

## Rationale

### In-core Compatibility Only

- **Strengths**: Single package to install.
- **Constraints**: Harder to evolve compat separately; boundary drift across modules.

### Dedicated Compat Package - Selected

- **Strengths**: Clear responsibility boundary and reduced duplication.
- **Constraints**: Requires packaging discipline and compat stability.

______________________________________________________________________

## Selection Guidance

- Import runtime backports from `di_effect_compat.{attrs,cache,contextlib,dispatch,resources,toml,zoneinfo}`, metadata helpers from `di_effect_compat.metadata`, and backend selectors from `di_effect_compat.map_backend`.
- Use `di_effect_compat.attrs.frozen` for value objects; compat guards Generic + slots when unsupported.
- Avoid direct imports of backport packages unless the module name matches stdlib.
- Treat compat as the SSOT for compatibility policy; do not add ad-hoc version checks.
- For `asyncio.run`/`create_task` on Python 3.6, use local shims per ADR-008; compat does not add wrapper modules.

### Derivation Steps - From Invariants to Design

1. Centralization -> dedicated compat package.
1. Zero overhead -> stdlib-first imports with no wrappers.

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Compat["Compat"]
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

**Isolation Mechanism**: Compat owns runtime backports/backends; core depends on compat directly.

______________________________________________________________________

## Impact Assessment

### Advantages

- **SSOT**: Single place for runtime compatibility policy.
- **Stability**: Compat provides stable import paths without extra core surface area.

### Risks and Mitigations

| Risk                | Impact                | Level  | Mitigation                                   |
| ------------------- | --------------------- | ------ | -------------------------------------------- |
| Split package drift | Inconsistent behavior | Medium | Shared CI matrix and contract tests          |
| Import confusion    | Incorrect module path | Low    | Documentation and migration shim (if needed) |

______________________________________________________________________

## Compatibility Strategy

- **Primary path**: Use stdlib modules when available (no wrapper cost).
- **Fallback path**: Use backport packages provided via `pyproject.toml` markers.
- **Fail-fast rule**: Required dependencies must raise explicit errors when missing; fallbacks are only for optional extras.
- **Backend selection**: Fast path when optional backends are available; fallback is always present when required deps are installed (ADR-029).
- **Public import paths**: `di_effect_compat.<capability>` + `di_effect_compat.metadata`; core does not re-export.
- **Asyncio shims**: For missing `asyncio.run`/`create_task` (3.6), use local shims as documented in ADR-008.

______________________________________________________________________

## Alternatives

| Option                | Assessment                       | Conclusion  |
| --------------------- | -------------------------------- | ----------- |
| Keep compat in core   | Blurs boundary and spreads logic | Not adopted |
| Ad-hoc version checks | Drift and inconsistency          | Not adopted |

______________________________________________________________________

## References

- **ADR-008**: Backports integration
- **ADR-009**: Type variable management
- **ADR-029**: MapBackend strategy and diagnostics

______________________________________________________________________

## Appendix

### A. Design Prototypes - Illustrative Only

```python
# di_effect_compat/metadata.py
try:
    from importlib import metadata
except ImportError:  # Python < 3.8
    import importlib_metadata as metadata

entry_points = metadata.entry_points
PackageNotFoundError = metadata.PackageNotFoundError

__all__ = ['metadata', 'entry_points', 'PackageNotFoundError']

# core module usage
from di_effect_compat.metadata import metadata
current = metadata.version('di-effect-core')
```

______________________________________________________________________

## Version History

| Version | Date       | Change                                                              |
| ------- | ---------- | ------------------------------------------------------------------- |
| 1.6     | 2026-02-13 | Add fail-fast rule for required compat dependencies                 |
| 1.5     | 2026-01-28 | Split compat backports into per-capability di_effect_compat modules |
| 1.4     | 2026-01-28 | Rename compat backend selector module to map_backend                |
| 1.3     | 2026-01-28 | Remove backports re-export shim; compat surface defined             |
| 1.2     | 2026-01-28 | Introduce capability-driven di_effect_compat.attrs slots guard      |
| 1.1     | 2026-01-26 | Remove core re-export requirement                                   |
| 1.0     | 2026-01-26 | Initial version                                                     |
