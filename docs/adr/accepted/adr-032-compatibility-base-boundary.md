# ADR-032: Compatibility Package Boundary

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Last Updated**: 2026-04-01
- **Decision Date**: 2026-01-26
- **Updated**: 2026-04-01
- **Latest Version**: 1.7
- **Scope**: [di-effect-core](../../../packages/di-effect-core/README.md) / Global / compatibility boundary
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR defines the package boundary for runtime compatibility and
> backend selection; it does not change core semantics.
>
> **Ops Note**: Backport details are defined in
> [ADR-008](adr-008-backports-integration.md); MapBackend strategy is defined in
> [ADR-029](adr-029-mapbackend-strategy.md).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Import runtime backports and backend selection from the compatibility package; core
> depends on compat directly.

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

di-effect-core must support Python 3.6+ while minimizing conditional logic scattered across modules.
Backports and backend selection are cross-cutting concerns that benefit from a dedicated
compatibility boundary.

The ecosystem also includes stdlib-like modules and extensions that should rely on a stable compat
package instead of duplicating fallback logic.

______________________________________________________________________

## Problem Statement

**Core Question**: How should the ecosystem centralize runtime backports and backend selection while
keeping stable import paths and zero-overhead behavior on modern Python?

### First-Principles Requirements - Invariants

- **Centralization**: Compatibility logic lives in one package boundary.
- **Zero overhead**: Modern Python paths must not pay extra wrapper costs.
- **Single authority**: Each governed compatibility capability has exactly one canonical authority
  (`compat`, `stdlib_same_name`, or `local_shim`).

### Functional Requirements

- Move runtime backports and backend selection into a dedicated package.
- Use compat as the public import path for runtime backports and backend selection.
- Avoid wrapping stdlib-name backports (contextvars, graphlib) to keep import parity.
- For governed implementation surfaces, forbid second shared compatibility implementations outside
  the registered canonical authority and explicit exception list.
- Provide deterministic selection and diagnostics for backends.
- Keep version markers and dependency ranges in [`pyproject.toml`](../../../pyproject.toml).

### Assumptions

- A separate distribution
  [`di-effect-compat`](../../../packages/di-effect-compat/README.md) can be released alongside core.
- Core can depend on compat without adding an extra re-export layer.

### Non-Goals

- Bundling optional integrations or exporters in compat.
- Providing new runtime features beyond backports and backend selection.
- Replacing user-defined compatibility shims.

### Performance and Stability Targets

**Budget note**: Targets are centralized in [ADR Budget Targets](../../guides/perf/benchmarks.md).
This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **Compatibility**: Python 3.6+; CI matrix SSOT in [`tox.ini`](../../../tox.ini) `envlist` (see
  [tox.ini](../../../tox.ini)).
- **Backports**: Allowed; typing-only backports use `typing_extensions`
  ([ADR-009](adr-009-type-variable-management.md)).
- **Project Standard**: Use
  [`di_effect_compat.attrs.frozen`](../../../packages/di-effect-compat/src/di_effect_compat/attrs.py)
  (wrapper with capability-driven slots
  guard for Generic + slots) for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)](../../../rules/guidelines/context_rationale.md#attrs-reduce-boilerplate)).
- **Dependency Versions**: Version ranges and markers are SSOT in
  [pyproject.toml](../../../pyproject.toml).
- **Dependency reuse**: Prefer stdlib and packages in [`pyproject.toml`](../../../pyproject.toml); no bespoke compat
  frameworks.
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

______________________________________________________________________

## Decision

**Selected Approach**: Introduce
[`di-effect-compat`](../../../packages/di-effect-compat/README.md) as the SSOT for runtime
backports and backend selection; core depends on compat directly and does not re-export.

### Key Properties Coverage

| Invariant        | How the design guarantees it                             |
| ---------------- | -------------------------------------------------------- |
| Centralization   | Backports/backends live in compat package                |
| Zero overhead    | Stdlib paths used directly when available                |
| Single authority | Canonical authority and exceptions are tracked as policy |

### Key Object Mapping - SSOT

| Component             | Location                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | Rationale                                |
| --------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------- |
| Runtime backports     | [`di_effect_compat.attrs`](../../../packages/di-effect-compat/src/di_effect_compat/attrs.py), [`di_effect_compat.cache`](../../../packages/di-effect-compat/src/di_effect_compat/cache.py), [`di_effect_compat.contextlib`](../../../packages/di-effect-compat/src/di_effect_compat/contextlib.py), [`di_effect_compat.dispatch`](../../../packages/di-effect-compat/src/di_effect_compat/dispatch.py), [`di_effect_compat.resources`](../../../packages/di-effect-compat/src/di_effect_compat/resources.py), [`di_effect_compat.toml`](../../../packages/di-effect-compat/src/di_effect_compat/toml.py), [`di_effect_compat.zoneinfo`](../../../packages/di-effect-compat/src/di_effect_compat/zoneinfo.py) | Consolidated stdlib/backport shims       |
| Metadata helpers      | [`di_effect_compat.metadata`](../../../packages/di-effect-compat/src/di_effect_compat/metadata.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           | importlib.metadata/entry_points boundary |
| MapBackend selection  | [`di_effect_compat.map_backend`](../../../packages/di-effect-compat/src/di_effect_compat/map_backend.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | Single backend selector                  |
| Attrs wrapper         | [`di_effect_compat.attrs`](../../../packages/di-effect-compat/src/di_effect_compat/attrs.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | Slots default to attrs; Generic guard    |
| Public import paths   | [`di_effect_compat.<capability>`](../../../packages/di-effect-compat/README.md) + [`di_effect_compat.metadata`](../../../packages/di-effect-compat/src/di_effect_compat/metadata.py)                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | Single stable import paths               |
| Stdlib-name backports | Direct stdlib import path                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    | Avoid wrapper overhead                   |

**Notes**:

- `contextvars` and `graphlib` use the stdlib import path; backport packages provide the same module
  name on older Python.
- Core modules import compat symbols directly from `di_effect_compat` to avoid indirection.
- Governed implementation surfaces must not add second shared compatibility implementations;
  exceptions must be registered as `stdlib_same_name` or `local_shim` authorities.
- Wrapper exceptions in the tracked compatibility-authority policy must carry an owner, reason, and
  review expiry; anonymous permanent allowlists are not allowed.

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

- Import runtime backports from
  [`di_effect_compat.attrs`](../../../packages/di-effect-compat/src/di_effect_compat/attrs.py),
  [`di_effect_compat.cache`](../../../packages/di-effect-compat/src/di_effect_compat/cache.py),
  [`di_effect_compat.contextlib`](../../../packages/di-effect-compat/src/di_effect_compat/contextlib.py),
  [`di_effect_compat.dispatch`](../../../packages/di-effect-compat/src/di_effect_compat/dispatch.py),
  [`di_effect_compat.resources`](../../../packages/di-effect-compat/src/di_effect_compat/resources.py),
  [`di_effect_compat.toml`](../../../packages/di-effect-compat/src/di_effect_compat/toml.py), and
  [`di_effect_compat.zoneinfo`](../../../packages/di-effect-compat/src/di_effect_compat/zoneinfo.py);
  import metadata helpers from
  [`di_effect_compat.metadata`](../../../packages/di-effect-compat/src/di_effect_compat/metadata.py)
  and backend selectors from
  [`di_effect_compat.map_backend`](../../../packages/di-effect-compat/src/di_effect_compat/map_backend.py).
- Use
  [`di_effect_compat.attrs.frozen`](../../../packages/di-effect-compat/src/di_effect_compat/attrs.py)
  for value objects; compat guards Generic + slots when
  unsupported.
- Avoid direct imports of backport packages unless the module name matches stdlib.
- Treat compat as the SSOT for compatibility policy; do not add ad-hoc version checks.
- If a compatibility capability already has a canonical authority, call it directly instead of
  adding passthrough wrappers, duplicate fallback logic, or secondary shims.
- Register any new canonical authority or exception in the tracked compatibility-authority policy
  before adding implementation code, and keep exception entries reviewable with owner/reason/expiry
  metadata.
- For `asyncio.run`/`create_task` on Python 3.6, use local shims per
  [ADR-008](adr-008-backports-integration.md); compat does not add wrapper modules.

### Derivation Steps - From Invariants to Design

1. Centralization -> dedicated compat package.
1. Zero overhead -> stdlib-first imports with no wrappers.

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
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

| Risk                | Impact                | Level  | Mitigation                                         |
| ------------------- | --------------------- | ------ | -------------------------------------------------- |
| Split package drift | Inconsistent behavior | Medium | Shared CI matrix and contract tests                |
| Import confusion    | Incorrect module path | Low    | Documentation and import-path migration (no shims) |

______________________________________________________________________

## Compatibility Strategy

- **Primary path**: Use stdlib modules when available (no wrapper cost).
- **Fallback path**: Use backport packages provided via [`pyproject.toml`](../../../pyproject.toml) markers.
- **Fail-fast rule**: Required dependencies must raise explicit errors when missing; fallbacks are
  only for optional extras.
- **Backend selection**: Fast path when optional backends are available; fallback is always present
  when required deps are installed ([ADR-029](adr-029-mapbackend-strategy.md)).
- **Public import paths**:
  [`di_effect_compat.<capability>`](../../../packages/di-effect-compat/README.md) +
  [`di_effect_compat.metadata`](../../../packages/di-effect-compat/src/di_effect_compat/metadata.py);
  core does not re-export.
- **Asyncio shims**: For missing `asyncio.run`/`create_task` (3.6), use local shims as documented in
  [ADR-008](adr-008-backports-integration.md).

______________________________________________________________________

## Alternatives

| Option                | Assessment                       | Conclusion  |
| --------------------- | -------------------------------- | ----------- |
| Keep compat in core   | Blurs boundary and spreads logic | Not adopted |
| Ad-hoc version checks | Drift and inconsistency          | Not adopted |

______________________________________________________________________

## References

- [ADR-008](adr-008-backports-integration.md): Backports integration
- [ADR-009](adr-009-type-variable-management.md): Type variable management
- [ADR-029](adr-029-mapbackend-strategy.md): MapBackend strategy and diagnostics

______________________________________________________________________

## Appendix

### Design Prototypes - Illustrative Only

```python
# di_effect_compat/metadata.py
try:
    from importlib import metadata
except ImportError:  # Python < 3.8
    import importlib_metadata as metadata

entry_points = metadata.entry_points
PackageNotFoundError = metadata.PackageNotFoundError

__all__ = ["metadata", "entry_points", "PackageNotFoundError"]

# core module usage
from di_effect_compat.metadata import metadata

current = metadata.version("di-effect-core")
```

______________________________________________________________________

## Version History

| Version | Date       | Change                                                                                                                               |
| ------- | ---------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| 1.7     | 2026-04-01 | Add single-authority governance rule and tracked policy for canonical compat capability ownership                                    |
| 1.6     | 2026-02-13 | Add fail-fast rule for required compat dependencies                                                                                  |
| 1.5     | 2026-01-28 | Split compat backports into per-capability di_effect_compat modules                                                                  |
| 1.4     | 2026-01-28 | Rename compat backend selector module to [`map_backend`](../../../packages/di-effect-compat/src/di_effect_compat/map_backend.py)     |
| 1.3     | 2026-01-28 | Remove backports re-export shim; compat surface defined                                                                              |
| 1.2     | 2026-01-28 | Introduce capability-driven [`di_effect_compat.attrs`](../../../packages/di-effect-compat/src/di_effect_compat/attrs.py) slots guard |
| 1.1     | 2026-01-26 | Remove core re-export requirement                                                                                                    |
| 1.0     | 2026-01-26 | Initial version                                                                                                                      |
