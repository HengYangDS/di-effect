---
id: ADR-008-backports-integration
kind: ADR
status: accepted
owner: architecture-committee
date: 2026-01-21
decision_version: 3.12
decision_changed: 2026-05-20
record_reviewed: 2026-05-20
summary: Backports Integration
supersedes:
superseded_by:
links:
---

# ADR-008: Backports Integration

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P1
- **Status**: Accepted
- **Decision Date**: 2026-01-21
- **Decision Version**: 3.12
- **Decision Change Date**: 2026-05-20
- **Record Review Date**: 2026-05-20
- **Scope**: [di-effect-core](../../../packages/di-effect-core/README.md) / Module / runtime
  backports
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [ADR Index](../adr-index.md)

> **Boundary Statement**: This ADR covers runtime stdlib and feature backports for di-effect-core;
> typing backports are handled in [ADR-009](adr-009-type-variable-management.md); the compat
> boundary is defined in [ADR-032](adr-032-python-portability-boundary.md).
>
> **Ops Note**: Dependency ranges and environment markers are SSOT in
> [pyproject.toml](../../../pyproject.toml); fallback behavior is defined in
> [Compatibility Strategy](#compatibility-strategy).
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Use the compatibility layer for stdlib backports; prefer stdlib implementations on
> newer Python and keep version gates centralized.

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

di-effect-core must support Python 3.12+ while keeping the core codebase clean and maintainable.
Several stdlib features are missing on older versions, and distributing ad-hoc version checks across
the codebase increases complexity and behavior drift risk.

The framework therefore needs a dedicated compat layer that provides stable import paths under
[`di_effect_foundation`][ref-1] (per-capability modules like
[`di_effect_foundation.runtime.cache`][ref-2], [`di_effect_foundation.stdlib.contextlib`][ref-3],
[`di_effect_foundation.packaging.resources`][ref-4],
[`di_effect_foundation.stdlib.zoneinfo`][ref-5], [`di_effect_foundation.packaging.toml`][ref-6],
[`di_effect_foundation.runtime.attrs`][ref-7]), uses stdlib when available, and falls back to proven
backport packages only when the relevant scope requires it.

---

## Problem Statement

**Core Question**: How should di-effect-core integrate runtime backports in a zero-overhead,
consistent, and maintainable way across Python 3.12+?

### First-Principles Requirements - Invariants

- **Zero overhead**: When stdlib is available, use it directly with no wrapper cost.
- **Stable import paths**: All versions import runtime backports through
  `di_effect_foundation.<capability>` modules (and
  [`di_effect_foundation.packaging.distribution`][ref-8] for importlib metadata).
- **Behavioral parity**: Fallbacks preserve the observable behavior used by the core.
- **Deterministic selection**: Feature detection is used instead of version checks.
- **Single authority**: Each governed python portability capability has one canonical authority and
  must not gain a second shared implementation.

### Functional Requirements

- Provide backports for core runtime needs (cache, cached_property, singledispatchmethod,
  asynccontextmanager, nullcontext, importlib metadata/resources, ZoneInfo, tomllib).
- Ensure `entry_points` supports parameters (for example `group`) and fall back when it does not.
- Expose a controlled public surface via `__all__`.
- Keep typing backports out of this module ([ADR-009](adr-009-type-variable-management.md)).
- Keep `contextvars` on the stdlib import path (backport provides the same module name).
- Keep `graphlib` on the stdlib import path; `graphlib_backport` provides the module on Python < 3.9
  (no re-export).
- Expose runtime backports via
  `di_effect_foundation.{attrs,cache,contextlib,dispatch,resources,toml,zoneinfo}` in the compat
  boundary ([ADR-032](adr-032-python-portability-boundary.md)) as the public import paths; importlib
  metadata helpers live in [`di_effect_foundation.packaging.distribution`][ref-9].
- Track the canonical authority kind for each governed python portability capability.

**Continued**:

- Provide executor-backed sync-call bridging via the repo-owned [`run_sync_callable`][ref-10] helper
  (no extra dependency).
- For `asyncio.run` and `asyncio.create_task` (missing on 3.6), use repo-owned fallbacks
  (`loop.run_until_complete`, `asyncio.ensure_future`) instead of adding new backport packages.

### Assumptions

- CI validates import behavior across the compatibility window.
- Backport packages are available via [`pyproject.toml`](../../../pyproject.toml) environment
  markers.

### Non-Goals

- Full stdlib coverage for older versions.
- Typing backports (use `typing_extensions` per [ADR-009](adr-009-type-variable-management.md)).
- Version-based branching in call sites.
- Modules whose backport import behavior is identical to stdlib (for example `graphlib`) are
  excluded from compat wrappers.
- Backporting `asyncio.run`/`create_task` via third-party packages or new python portability modules
  is out of scope; use repo-owned helpers where needed.

### Performance and Stability Targets

**Budget note**: Targets are centralized in [ADR Budget Targets](../../guides/perf/benchmarks.md).
This ADR defines which budgets apply.

---

## Constraints

- **Compatibility**: Python 3.12+; CI matrix SSOT in [`tox.ini`](../../../tox.ini) `envlist` (see
  [tox.ini](../../../tox.ini)).
- **Backports**: Allowed for runtime stdlib/feature gaps; typing backports only via
  `typing_extensions`.
- **Project Standard**: Use [`di_effect_foundation.runtime.attrs.frozen`][ref-11] for simple value
  objects; no dataclasses ([Guidelines: Context + Rationale (Docs Mirror)][ref-12]).
- **Dependency Policy**: Prefer stdlib implementations when available; use backports only for
  defined gaps.
- **Dependency reuse**: Prefer mature packages in [`pyproject.toml`](../../../pyproject.toml); avoid
  bespoke frameworks.
- **Dependency Versions**: Pins and ranges are SSOT in [pyproject.toml](../../../pyproject.toml);
  older versions may be pinned while newer versions use compatible ranges.
- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

**Continued**:

- **Python-portability boundary**: Runtime backports live in
  [`di_effect_foundation.<capability>`](../../../packages/di-effect-foundation/README.md); importlib
  metadata helpers live in [`di_effect_foundation.packaging.distribution`][ref-13]; core depends on
  compat directly ([ADR-032](adr-032-python-portability-boundary.md)).

---

## Decision

**Selected Approach**: Provide per-capability python portability modules under
[`di_effect_foundation`][ref-14] (attrs/cache/contextlib/dispatch/resources/toml/zoneinfo) with
stdlib-first, backport-fallback imports; keep importlib metadata helpers in
[`di_effect_foundation.packaging.distribution`][ref-15].

### Key Properties Coverage

| Invariant               | How the design guarantees it                                                                                                                                                                                                                                                |
| ----------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Zero overhead           | Import stdlib directly when available                                                                                                                                                                                                                                       |
| Stable import paths     | Use [`di_effect_foundation.<capability>`](../../../packages/di-effect-foundation/README.md) modules (and [`di_effect_foundation.packaging.distribution`](../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/distribution.py) for importlib metadata) |
| Behavioral parity       | Fallback packages chosen for compatible semantics                                                                                                                                                                                                                           |
| Deterministic selection | Try/except feature detection, not version checks                                                                                                                                                                                                                            |

### Key Object Mapping - SSOT

| Component           | Data Structure                                                                                                                                                                                                                       | Rationale                                |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------- |
| Runtime backports   | [`di_effect_foundation.<capability>`](../../../packages/di-effect-foundation/README.md)                                                                                                                                              | Centralized backports by capability      |
| Metadata helpers    | [`di_effect_foundation.packaging.distribution`](../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/distribution.py)                                                                                           | importlib.metadata/entry_points boundary |
| Public import paths | [`di_effect_foundation.<capability>`](../../../packages/di-effect-foundation/README.md) + [`di_effect_foundation.packaging.distribution`](../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/distribution.py) | Stable import paths for users            |
| Public API          | `__all__` in each python portability module                                                                                                                                                                                          | SSOT for allowed backports               |
| Entry points shim   | Signature-based fallback                                                                                                                                                                                                             | Ensures parameter support consistency    |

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
- New canonical authorities must also update the tracked python-portability-authority policy.
- `graphlib` is intentionally not wrapped because `graphlib_backport` provides the stdlib import
  path on Python < 3.9.
- Executor-backed sync-call execution is provided by the repo-owned [`run_sync_callable`][ref-16]
  helper, not in python portability modules.

**Canonical module entrypoints**:

- [`di_effect_foundation.runtime.attrs`][ref-17]
- [`di_effect_foundation.runtime.cache`][ref-18]
- [`di_effect_foundation.stdlib.contextlib`][ref-19]
- [`di_effect_foundation.stdlib.datetime`][ref-20]
- [`di_effect_foundation.runtime.dispatch`][ref-21]
- [`di_effect_foundation.packaging.distribution`][ref-22]
- [`di_effect_foundation.stdlib.pathlib`][ref-23]
- [`di_effect_foundation.packaging.resources`][ref-24]
- [`di_effect_foundation.stdlib.strings`][ref-25]
- [`di_effect_foundation.packaging.toml`][ref-26]
- [`di_effect_foundation.stdlib.zoneinfo`][ref-27]

---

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

---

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
1. For retired legacy runtimes that lack `asyncio.run`/`create_task`, use a repo-owned helper (event
   loop + `ensure_future`) in tests/tools.

### Derivation Steps - From Invariants to Design

1. Zero-overhead invariant -> stdlib-first imports.
1. Deterministic selection -> feature detection with fallback.

---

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
`di_effect_foundation.{attrs,cache,contextlib,dispatch,resources,toml,zoneinfo}` (runtime backports)
and [`di_effect_foundation.packaging.distribution`][ref-28]; core modules import compat directly.

---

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

1. CI imports `di_effect_foundation.{attrs,cache,contextlib,dispatch,resources,toml,zoneinfo}` and
   [`di_effect_foundation.packaging.distribution`][ref-29] across the compatibility window.
1. `entry_points` parameter support is validated on old and new versions.
1. Backport dependencies resolve via [`pyproject.toml`](../../../pyproject.toml) markers.

---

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
  [`di_effect_foundation.packaging.distribution`][ref-30]
  ([ADR-025](adr-025-optional-dependencies.md)).
- **Graphlib import path**: `graphlib_backport` supplies stdlib import semantics on Python < 3.9; do
  not re-export.
- **Asyncio helpers**: For retired legacy runtimes, replace `asyncio.run` with
  `loop.run_until_complete` and `asyncio.create_task` with `asyncio.ensure_future` in repo-owned
  helpers (tests/tools). No new python portability module is introduced unless reused widely.

---

## Alternatives

| Option                   | Assessment                      | Conclusion  |
| ------------------------ | ------------------------------- | ----------- |
| Support Python 3.8+ only | Breaks compatibility window     | Not adopted |
| Per-version branching    | High maintenance and drift risk | Not adopted |
| Vendor custom shims      | High ongoing maintenance        | Not adopted |

---

## References

- **[ADR-009](adr-009-type-variable-management.md)**: Type Variable Management (typing backports)
- **[ADR-025](adr-025-optional-dependencies.md)**: Optional Dependencies (Lazy Resolution)
- **[ADR-032](adr-032-python-portability-boundary.md)**: Python portability boundary
- typing_extensions: <https://pypi.org/project/typing-extensions/>
- importlib_metadata: <https://pypi.org/project/importlib-metadata/>
- importlib_resources: <https://pypi.org/project/importlib-resources/>
- backports.zoneinfo: <https://pypi.org/project/backports.zoneinfo/>

**Continued**:

- async_generator: <https://pypi.org/project/async_generator/>
- tomli: <https://pypi.org/project/tomli/>

---

## Appendix

### Design Prototypes - Representative Examples

#### Compat Patches Skeleton - Illustrative Only

```python
from di_effect_foundation.runtime.cache import cache, cached_property
from di_effect_foundation.stdlib.contextlib import asynccontextmanager, nullcontext
from di_effect_foundation.runtime.dispatch import singledispatchmethod
from di_effect_foundation.packaging.distribution import (
    PackageNotFoundError,
    entry_points,
    metadata,
)
from di_effect_foundation.packaging.resources import files, resources
from di_effect_foundation.stdlib.zoneinfo import ZoneInfo, available_timezones
from di_effect_foundation.packaging.toml import tomllib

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

from di_effect_foundation.packaging.distribution import metadata


def entry_points(group: Any = None) -> Any:
    eps = metadata.entry_points
    if "group" in inspect.signature(eps).parameters:
        return eps(group=group) if group else eps()
    return eps().get(group, []) if group else eps()
```

#### Usage Example - Illustrative Only

```python
from typing import Any
from di_effect_foundation.runtime.cache import cached_property
from di_effect_foundation.packaging.distribution import entry_points
from di_effect_foundation.stdlib.zoneinfo import (
    available_timezones as zoneinfo_timezones,
)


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

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                                                                                                        | Impact                                                             | Evidence                                                                |
| ------- | ---------- | ------------ | -------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------- |
| 3.12    | 2026-05-20 | Amended      | Move active runtime portability imports from the compat package name to the foundation package name for the Python 3.12 epoch          | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 3.11    | 2026-04-01 | Amended      | Add single-authority governance rule and require tracked canonical-authority policy updates for new exceptions                         | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                         |
| 3.10    | 2026-02-14 | Amended      | Require direct public exports in python portability capability modules (no private alias re-exports)                                   | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 3.9     | 2026-01-31 | Amended      | Split runtime backports into per-capability di_effect_python portability modules; update Python-portability boundary wording           | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 3.8     | 2026-01-28 | Amended      | Use backports.cached_property fallback; remove slots-safe guarantee                                                                    | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Rationale](#rationale)                         |
| 3.7     | 2026-01-28 | Amended      | Remove backports re-export shim; compat surface defined in di_effect_compat                                                            | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 3.6     | 2026-01-28 | Amended      | Feature-oriented python portability modules and slots-safe cached_property fallback                                                    | Changes active ruling while preserving the decision identity.      | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 3.5     | 2026-01-27 | Clarified    | Remove core re-export requirement; centralize ADR budget targets in BENCHMARK_SPEC; document asyncio.run/create_task fallback strategy | Narrows interpretation without expanding decision authority.       | [Performance and Stability Targets](#performance-and-stability-targets) |
| 3.4     | 2026-01-26 | Clarified    | Align Python-portability boundary and re-export paths                                                                                  | Narrows interpretation without expanding decision authority.       | [Decision](#decision) + [Architecture Boundary](#architecture-boundary) |
| 1.0     | 2026-01-21 | Accepted     | Initial version, backports policy defined                                                                                              | Establishes initial architecture authority for the declared scope. | [Problem Statement](#problem-statement) + [Decision](#decision)         |

[ref-1]: ../../../packages/di-effect-foundation/src/di_effect_foundation/__init__.py
[ref-10]: ../../../packages/di-effect-core/src/di_effect_core/concurrency/asyncio.py
[ref-11]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
[ref-12]: ../../../rules/guidelines/context_rationale.md#attrs-reduce-boilerplate
[ref-13]: ../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/distribution.py
[ref-14]: ../../../packages/di-effect-foundation/src/di_effect_foundation/__init__.py
[ref-15]: ../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/distribution.py
[ref-16]: ../../../packages/di-effect-core/src/di_effect_core/concurrency/asyncio.py
[ref-17]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
[ref-18]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/cache.py
[ref-19]: ../../../packages/di-effect-foundation/src/di_effect_foundation/stdlib/contextlib.py
[ref-2]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/cache.py
[ref-20]: ../../../packages/di-effect-foundation/src/di_effect_foundation/stdlib/datetime.py
[ref-21]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/dispatch.py
[ref-22]: ../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/distribution.py
[ref-23]: ../../../packages/di-effect-foundation/src/di_effect_foundation/stdlib/pathlib.py
[ref-24]: ../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/resources.py
[ref-25]: ../../../packages/di-effect-foundation/src/di_effect_foundation/stdlib/strings.py
[ref-26]: ../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/toml.py
[ref-27]: ../../../packages/di-effect-foundation/src/di_effect_foundation/stdlib/zoneinfo.py
[ref-28]: ../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/distribution.py
[ref-29]: ../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/distribution.py
[ref-3]: ../../../packages/di-effect-foundation/src/di_effect_foundation/stdlib/contextlib.py
[ref-30]: ../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/distribution.py
[ref-4]: ../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/resources.py
[ref-5]: ../../../packages/di-effect-foundation/src/di_effect_foundation/stdlib/zoneinfo.py
[ref-6]: ../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/toml.py
[ref-7]: ../../../packages/di-effect-foundation/src/di_effect_foundation/runtime/attrs.py
[ref-8]: ../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/distribution.py
[ref-9]: ../../../packages/di-effect-foundation/src/di_effect_foundation/packaging/distribution.py
