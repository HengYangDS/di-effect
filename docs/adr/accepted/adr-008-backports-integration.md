# ADR-008: Backports Integration

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Last Updated**: 2026-04-01
- **Decision Date**: 2026-01-21
- **Updated**: 2026-04-01
- **Latest Version**: 3.11
- **Scope**: [di-effect-core](../../../packages/di-effect-core/README.md) / Module / runtime backports
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR covers runtime stdlib and feature backports for di-effect-core;
> typing backports are handled in [ADR-009](adr-009-type-variable-management.md); the compat
> boundary is defined in [ADR-032](adr-032-compatibility-base-boundary.md).
>
> **Ops Note**: Dependency ranges and environment markers are SSOT in
> [pyproject.toml](../../../pyproject.toml); fallback behavior is defined in
> [Compatibility Strategy](#compatibility-strategy).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Use the compatibility layer for stdlib backports; prefer stdlib implementations on
> newer Python and keep version gates centralized.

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

di-effect-core must support Python 3.6+ while keeping the core codebase clean and maintainable.
Several stdlib features are missing on older versions, and distributing ad-hoc version checks across
the codebase increases complexity and behavior drift risk.

The framework therefore needs a dedicated compat layer that provides stable import paths under
[`di_effect_compat`](../../../packages/di-effect-compat/src/di_effect_compat/__init__.py)
(per-capability modules like
[`di_effect_compat.cache`](../../../packages/di-effect-compat/src/di_effect_compat/cache.py),
[`di_effect_compat.contextlib`](../../../packages/di-effect-compat/src/di_effect_compat/contextlib.py),
[`di_effect_compat.resources`](../../../packages/di-effect-compat/src/di_effect_compat/resources.py),
[`di_effect_compat.zoneinfo`](../../../packages/di-effect-compat/src/di_effect_compat/zoneinfo.py),
[`di_effect_compat.toml`](../../../packages/di-effect-compat/src/di_effect_compat/toml.py),
[`di_effect_compat.attrs`](../../../packages/di-effect-compat/src/di_effect_compat/attrs.py)),
uses stdlib when available, and falls back to proven backport packages only when needed.

______________________________________________________________________

## Problem Statement

**Core Question**: How should di-effect-core integrate runtime backports in a zero-overhead,
consistent, and maintainable way across Python 3.6+?

### First-Principles Requirements - Invariants

- **Zero overhead**: When stdlib is available, use it directly with no wrapper cost.
- **Stable import paths**: All versions import runtime backports through
  `di_effect_compat.<capability>` modules (and
  [`di_effect_compat.metadata`](../../../packages/di-effect-compat/src/di_effect_compat/metadata.py)
  for importlib metadata).
- **Behavioral parity**: Fallbacks preserve the observable behavior used by the core.
- **Deterministic selection**: Feature detection is used instead of version checks.
- **Single authority**: Each governed compatibility capability has one canonical authority and must
  not gain a second shared implementation.

### Functional Requirements

- Provide backports for core runtime needs (cache, cached_property, singledispatchmethod,
  asynccontextmanager, nullcontext, importlib metadata/resources, ZoneInfo, tomllib).
- Ensure `entry_points` supports parameters (for example `group`) and fall back when it does not.
- Expose a controlled public surface via `__all__`.
- Keep typing backports out of this module
  ([ADR-009](adr-009-type-variable-management.md)).
- Keep `contextvars` on the stdlib import path (backport provides the same module name).
- Keep `graphlib` on the stdlib import path; `graphlib_backport` provides the module on Python < 3.9
  (no re-export).
- Expose runtime backports via
  `di_effect_compat.{attrs,cache,contextlib,dispatch,resources,toml,zoneinfo}` in the compat
  boundary ([ADR-032](adr-032-compatibility-base-boundary.md)) as the public import paths;
  importlib metadata helpers live in
  [`di_effect_compat.metadata`](../../../packages/di-effect-compat/src/di_effect_compat/metadata.py).
- Track canonical authority and exception kind for each governed compatibility capability.

**Continued**:

- Provide `asyncio.to_thread` compatibility via a local shim using stdlib executors (no extra
  dependency).
- For `asyncio.run` and `asyncio.create_task` (missing on 3.6), use local fallbacks
  (`loop.run_until_complete`, `asyncio.ensure_future`) instead of adding new backport packages.

### Assumptions

- CI validates import behavior across the compatibility window.
- Backport packages are available via [`pyproject.toml`](../../../pyproject.toml) environment markers.

### Non-Goals

- Full stdlib coverage for older versions.
- Typing backports (use `typing_extensions` per
  [ADR-009](adr-009-type-variable-management.md)).
- Version-based branching in call sites.
- Modules whose backport import behavior is identical to stdlib (for example `graphlib`) are
  excluded from compat wrappers.
- Backporting `asyncio.run`/`create_task` via third-party packages or new compat modules is out of
  scope; use local shims where needed.

### Performance and Stability Targets

**Budget note**: Targets are centralized in [ADR Budget Targets](../../guides/perf/benchmarks.md).
This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **Compatibility**: Python 3.6+; CI matrix SSOT in [`tox.ini`](../../../tox.ini) `envlist` (see
  [tox.ini](../../../tox.ini)).
- **Backports**: Allowed for runtime stdlib/feature gaps; typing backports only via
  `typing_extensions`.
- **Project Standard**: Use
  [`di_effect_compat.attrs.frozen`](../../../packages/di-effect-compat/src/di_effect_compat/attrs.py)
  for simple value objects; no dataclasses
  ([Guidelines: Context + Rationale (Docs
  Mirror)](../../../rules/guidelines/context_rationale.md#attrs-reduce-boilerplate)).
- **Dependency Policy**: Prefer stdlib implementations when available; use backports only for
  defined gaps.
- **Dependency reuse**: Prefer mature packages in [`pyproject.toml`](../../../pyproject.toml); avoid bespoke frameworks.
- **Dependency Versions**: Pins and ranges are SSOT in [pyproject.toml](../../../pyproject.toml);
  older versions may be pinned while newer versions use compatible ranges.
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

**Continued**:

- **Compat boundary**: Runtime backports live in
  [`di_effect_compat.<capability>`](../../../packages/di-effect-compat/README.md); importlib metadata
  helpers live in
  [`di_effect_compat.metadata`](../../../packages/di-effect-compat/src/di_effect_compat/metadata.py);
  core depends on compat directly ([ADR-032](adr-032-compatibility-base-boundary.md)).

______________________________________________________________________

## Decision

**Selected Approach**: Provide per-capability compat modules under
[`di_effect_compat`](../../../packages/di-effect-compat/src/di_effect_compat/__init__.py)
(attrs/cache/contextlib/dispatch/resources/toml/zoneinfo) with stdlib-first, backport-fallback
imports; keep importlib metadata helpers in
[`di_effect_compat.metadata`](../../../packages/di-effect-compat/src/di_effect_compat/metadata.py).

### Key Properties Coverage

| Invariant               | How the design guarantees it                                                                                                                                                                                                |
| ----------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Zero overhead           | Import stdlib directly when available                                                                                                                                                                                       |
| Stable import paths     | Use [`di_effect_compat.<capability>`](../../../packages/di-effect-compat/README.md) modules (and [`di_effect_compat.metadata`](../../../packages/di-effect-compat/src/di_effect_compat/metadata.py) for importlib metadata) |
| Behavioral parity       | Fallback packages chosen for compatible semantics                                                                                                                                                                           |
| Deterministic selection | Try/except feature detection, not version checks                                                                                                                                                                            |

### Key Object Mapping - SSOT

| Component           | Data Structure                                                                                                                                                                       | Rationale                                |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------- |
| Runtime backports   | [`di_effect_compat.<capability>`](../../../packages/di-effect-compat/README.md)                                                                                                      | Centralized backports by capability      |
| Metadata helpers    | [`di_effect_compat.metadata`](../../../packages/di-effect-compat/src/di_effect_compat/metadata.py)                                                                                   | importlib.metadata/entry_points boundary |
| Public import paths | [`di_effect_compat.<capability>`](../../../packages/di-effect-compat/README.md) + [`di_effect_compat.metadata`](../../../packages/di-effect-compat/src/di_effect_compat/metadata.py) | Stable import paths for users            |
| Public API          | `__all__` in each compat module                                                                                                                                                      | SSOT for allowed backports               |
| Entry points shim   | Signature-based fallback                                                                                                                                                             | Ensures parameter support consistency    |

### Public API Mapping - SSOT

| Capability                        | Stdlib Source                    | Fallback Package                            | Notes                                                                     |
| --------------------------------- | -------------------------------- | ------------------------------------------- | ------------------------------------------------------------------------- |
| `cache`                           | `functools.cache`                | `functools.lru_cache(maxsize=None)`         | Semantic equivalent                                                       |
| `cached_property`                 | `functools.cached_property`      | `backports.cached_property.cached_property` | Requires `__dict__`; slotted instances without `__dict__` are unsupported |
| `singledispatchmethod`            | `functools.singledispatchmethod` | `singledispatchmethod`                      | Method dispatch                                                           |
| `asynccontextmanager`             | `contextlib.asynccontextmanager` | `async_generator.asynccontextmanager`       | Async context                                                             |
| `nullcontext`                     | `contextlib.nullcontext`         | Local fallback                              | 3.6-only shim                                                             |
| `metadata`, `entry_points`        | `importlib.metadata`             | `importlib_metadata`                        | Require param-capable `entry_points`                                      |
| `resources`, `files`              | `importlib.resources`            | `importlib_resources`                       | Resource access                                                           |
| `ZoneInfo`, `available_timezones` | `zoneinfo`                       | `backports.zoneinfo`                        | Time zones                                                                |
| `tomllib`                         | `tomllib`                        | `tomli`                                     | TOML parsing                                                              |

**Notes**:

- `entry_points` requires parameter support; stdlib lacking parameters triggers fallback.
- `cached_property` fallback uses `backports.cached_property`; it relies on `__dict__` and does not
  support slots-only classes.
- New backports must update both `__all__` and this ADR.
- New canonical authorities and explicit exceptions must also update the tracked
  compatibility-authority policy.
- `graphlib` is intentionally not wrapped because `graphlib_backport` provides the stdlib import
  path on Python < 3.9.
- `asyncio.to_thread` compatibility is provided by a local shim in the async module, not in compat
  modules.

**Canonical module entrypoints**:

- [`di_effect_compat.attrs`](../../../packages/di-effect-compat/src/di_effect_compat/attrs.py)
- [`di_effect_compat.cache`](../../../packages/di-effect-compat/src/di_effect_compat/cache.py)
- [`di_effect_compat.contextlib`](../../../packages/di-effect-compat/src/di_effect_compat/contextlib.py)
- [`di_effect_compat.dispatch`](../../../packages/di-effect-compat/src/di_effect_compat/dispatch.py)
- [`di_effect_compat.metadata`](../../../packages/di-effect-compat/src/di_effect_compat/metadata.py)
- [`di_effect_compat.resources`](../../../packages/di-effect-compat/src/di_effect_compat/resources.py)
- [`di_effect_compat.toml`](../../../packages/di-effect-compat/src/di_effect_compat/toml.py)
- [`di_effect_compat.zoneinfo`](../../../packages/di-effect-compat/src/di_effect_compat/zoneinfo.py)

______________________________________________________________________

## Rationale

### Stdlib-first + fallback backports

- **Strengths**: Zero overhead on new Python; consistent API surface; proven backport packages.
- **Constraints**: Requires explicit dependency management and CI validation.

### Version checks at call sites

- **Strengths**: Simple to reason about in isolation.
- **Constraints**: Scattered logic, higher maintenance cost, and behavior drift risk.

### Vendored compatibility layer

- **Strengths**: Full control over behavior.
- **Constraints**: High maintenance and security burden.

______________________________________________________________________

## Selection Guidance

1. If a feature is typing-only, route it to [ADR-009](adr-009-type-variable-management.md)
   (`typing_extensions`).
1. If stdlib is present but behavior differs by version, add feature detection and fallback.
1. If stdlib and backport behavior are equivalent, import stdlib first and fall back via try/except.
1. If the backport import path mirrors stdlib behavior (for example `graphlib`), do not re-export
   it.
1. If a capability already has a canonical authority, do not add secondary wrappers or duplicate
   fallback implementations on governed surfaces.
1. Add the capability to `__all__` and update the Public API Mapping table.
1. For `asyncio.run`/`create_task` on Python 3.6, use a local shim (event loop + `ensure_future`) in
   tests/tools.

### Derivation Steps - From Invariants to Design

1. Zero-overhead invariant -> stdlib-first imports.
1. Deterministic selection -> feature detection with fallback.

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
flowchart LR
 subgraph Compat["Compat"]
 direction TB
 C2["Runtime backports"]:::core
 end
 subgraph Core["Core"]
 direction TB
 C1["Core modules"]:::boundary
 end
 subgraph Providers["Providers"]
 direction TB
 S1["Stdlib modules"]:::boundary
 S2["Backport packages"]:::boundary
 end
 C2 --> S1
 C2 --> S2
 C1 --> C2
 classDef core fill:#ffffff,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef boundary fill:#eef2ff,stroke:#6366f1,stroke-width:2px,color:#111827
```

**Isolation Mechanism**: Compatibility logic is confined to
`di_effect_compat.{attrs,cache,contextlib,dispatch,resources,toml,zoneinfo}` (runtime backports)
and
[`di_effect_compat.metadata`](../../../packages/di-effect-compat/src/di_effect_compat/metadata.py);
core modules import compat directly.

______________________________________________________________________

## Impact Assessment

### Advantages

- Single import path reduces version-specific branching.
- Zero overhead on modern Python; stable fallback on earlier supported Python.
- Centralized API list improves reviewability and auditing.

### Risks and Mitigations

| Risk                    | Impact                         | Level  | Mitigation                                                                        |
| ----------------------- | ------------------------------ | ------ | --------------------------------------------------------------------------------- |
| Backport behavior drift | Subtle runtime differences     | Medium | Lock ranges in [`pyproject.toml`](../../../pyproject.toml) and test key behaviors |
| Missing wheels          | Install failures on old Python | Medium | Environment markers and CI install checks                                         |
| API surface creep       | Uncontrolled growth            | Low    | `__all__` as SSOT + ADR update requirement                                        |

**Acceptance**: Implementation stage only.

1. CI imports `di_effect_compat.{attrs,cache,contextlib,dispatch,resources,toml,zoneinfo}` and
   [`di_effect_compat.metadata`](../../../packages/di-effect-compat/src/di_effect_compat/metadata.py)
   across the compatibility window.
1. `entry_points` parameter support is validated on old and new versions.
1. Backport dependencies resolve via [`pyproject.toml`](../../../pyproject.toml) markers.

______________________________________________________________________

## Compatibility Strategy

- **Stdlib first**: Prefer stdlib modules when available.
- **Fallback path**: Use backport packages via try/except imports.
- **Feature detection**: Validate capability (for example, `entry_points` signature) before
  accepting stdlib.
- **Direct exports**: Compat capability modules export public names directly; no private alias
  re-exports.
- **Dependency Policy**: Versions and markers are defined in
  [`pyproject.toml`](../../../pyproject.toml).
- **Optional dependencies**: Optional loaders must use
  [`di_effect_compat.metadata`](../../../packages/di-effect-compat/src/di_effect_compat/metadata.py)
  ([ADR-025](adr-025-optional-dependencies.md)).
- **Graphlib import path**: `graphlib_backport` supplies stdlib import semantics on Python < 3.9; do
  not re-export.
- **Asyncio helpers**: For Python 3.6, replace `asyncio.run` with `loop.run_until_complete` and
  `asyncio.create_task` with `asyncio.ensure_future` in local shims (tests/tools). No new compat
  module is introduced unless reused widely.

______________________________________________________________________

## Alternatives

| Option                   | Assessment                      | Conclusion  |
| ------------------------ | ------------------------------- | ----------- |
| Support Python 3.8+ only | Breaks compatibility window     | Not adopted |
| Per-version branching    | High maintenance and drift risk | Not adopted |
| Vendor custom shims      | High ongoing maintenance        | Not adopted |

______________________________________________________________________

## References

- **[ADR-009](adr-009-type-variable-management.md)**: Type Variable Management (typing backports)
- **[ADR-025](adr-025-optional-dependencies.md)**: Optional Dependencies (Lazy Resolution)
- **[ADR-032](adr-032-compatibility-base-boundary.md)**: Compatibility base boundary
- typing_extensions: <https://pypi.org/project/typing-extensions/>
- importlib_metadata: <https://pypi.org/project/importlib-metadata/>
- importlib_resources: <https://pypi.org/project/importlib-resources/>
- backports.zoneinfo: <https://pypi.org/project/backports.zoneinfo/>

**Continued**:

- async_generator: <https://pypi.org/project/async_generator/>
- tomli: <https://pypi.org/project/tomli/>

______________________________________________________________________

## Appendix

### Design Prototypes - Representative Examples

#### Compat Patches Skeleton - Illustrative Only

```python
from di_effect_compat.cache import cache, cached_property
from di_effect_compat.contextlib import asynccontextmanager, nullcontext
from di_effect_compat.dispatch import singledispatchmethod
from di_effect_compat.metadata import PackageNotFoundError, entry_points, metadata
from di_effect_compat.resources import files, resources
from di_effect_compat.zoneinfo import ZoneInfo, available_timezones
from di_effect_compat.toml import tomllib

__all__ = [
    "cache",
    "cached_property",
    "singledispatchmethod",
    "asynccontextmanager",
    "nullcontext",
    "metadata",
    "entry_points",
    "PackageNotFoundError",
    "resources",
    "files",
    "ZoneInfo",
    "available_timezones",
    "tomllib",
]

_unused_imports = (
    cache,
    cached_property,
    singledispatchmethod,
    asynccontextmanager,
    nullcontext,
    metadata,
    entry_points,
    PackageNotFoundError,
    resources,
    files,
    ZoneInfo,
    available_timezones,
    tomllib,
)
```

Notes:

- `contextvars` and `graphlib` are imported from stdlib paths; backports provide the same module
  path on older Python.
- `nullcontext` fallback must be local because there is no dedicated backport package.

#### entry_points Feature Detection - Illustrative Only

```python
from typing import Any
import inspect

from di_effect_compat.metadata import metadata


def entry_points(group: Any = None) -> Any:
    eps = metadata.entry_points
    if "group" in inspect.signature(eps).parameters:
        return eps(group=group) if group else eps()
    return eps().get(group, []) if group else eps()
```

#### Usage Example - Illustrative Only

```python
from typing import Any
from di_effect_compat.cache import cached_property
from di_effect_compat.metadata import entry_points
from di_effect_compat.zoneinfo import available_timezones as zoneinfo_timezones


class Plugins:
    @cached_property
    def hooks(self) -> Any:
        return list(entry_points(group="di_effect_core.runtime.effect.plugins"))


def available_timezones() -> list:
    return sorted(zoneinfo_timezones())
```

Notes:

- Imports are stable across versions; stdlib is used when available.
- Feature detection avoids explicit version checks in call sites.

______________________________________________________________________

## Version History

| Version | Date       | Change                                                                                                                                 |
| ------- | ---------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| 3.11    | 2026-04-01 | Add single-authority governance rule and require tracked canonical-authority policy updates for new exceptions                         |
| 3.10    | 2026-02-14 | Require direct public exports in compat capability modules (no private alias re-exports)                                               |
| 3.9     | 2026-01-31 | Split runtime backports into per-capability di_effect_compat modules; update compat boundary wording                                   |
| 3.8     | 2026-01-28 | Use backports.cached_property fallback; remove slots-safe guarantee                                                                    |
| 3.7     | 2026-01-28 | Remove backports re-export shim; compat surface defined in di_effect_compat                                                            |
| 3.6     | 2026-01-28 | Feature-oriented compat modules and slots-safe cached_property fallback                                                                |
| 3.5     | 2026-01-27 | Remove core re-export requirement; centralize ADR budget targets in BENCHMARK_SPEC; document asyncio.run/create_task fallback strategy |
| 3.4     | 2026-01-26 | Align compat boundary and re-export paths                                                                                              |
| 1.0     | 2026-01-21 | Initial version, backports policy defined                                                                                              |
