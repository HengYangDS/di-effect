# ADR-029: MapBackend Strategy and Diagnostics

- **Decision Makers**: Architecture Committee | Tech Lead
- **Priority**: P0
- **Status**: Accepted
- **Decision Date**: 2026-01-26
- **Updated**: 2026-02-20
- **Latest Version**: 1.5
- **Scope**: di-effect-core / Core / map_backend
- **Constraints**: See [Constraints](#constraints)
- **Reference map**: [../guides/data-platform/00_INTRO/02_OVERVIEW.md](../guides/data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

> **Boundary Statement**: This ADR defines MapBackend selection, semantics, and diagnostics; compat boundary is defined in ADR-032; immutability and version semantics are defined in ADR-001.
>
> **Ops Note**: Dependency ranges and extras are SSOT in `pyproject.toml`.
>
> **Release Gate**: See "Acceptance" in [Impact Assessment](#impact-assessment) (if applicable)
>
> **Usage**: Use this ADR as the SSOT for MapBackend selection, semantics, and diagnostic payloads.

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

Core data structures use a map abstraction for high-frequency lookup and updates. Enterprise environments require a fast backend when available, with a deterministic fallback when C extensions are unavailable.

A single MapBackend policy avoids drift, ensures consistent semantics, and enables diagnostics that detect backend differences across nodes.

______________________________________________________________________

## Problem Statement

**Core Question**: How should di-effect-core select and govern MapBackend implementations while ensuring stable semantics and diagnostics across environments?

### First-Principles Requirements - Invariants

- **Semantic invariant**: Map operations are consistent across backends.
- **Behavioral invariant**: Backend selection is deterministic and process-wide.

### Functional Requirements

- Auto-select a fast backend when available and fall back safely when not.
- Ensure consistent MapBackend semantics across backends.
- Expose backend selection diagnostics for observability.
- Keep selection logic minimal and cached.

### Assumptions

- **Fast path**: `immutables.Map` is available when the `immutables` extra is installed with a compatible wheel.
- **Fallback**: `pyrsistent.pmap` is always available (core dependency).

### Non-Goals

- Cross-process backend synchronization.
- Runtime hot-swapping of backend implementations.
- Exposing backend-specific APIs to user code.

### Performance and Stability Targets

**Budget note**: Targets are centralized in `guides/perf/01_BENCHMARKS.md` (ADR Budget Targets). This ADR defines which budgets apply.

______________________________________________________________________

## Constraints

- **Compatibility**: Python 3.6+; CI matrix SSOT in `tox.ini` `envlist` (see [tox.ini](../../../tox.ini)).
- **Backports**: Allowed; typing-only backports use `typing_extensions` (ADR-009); runtime gaps use ADR-008.
- **Dependency Policy**: `pyrsistent` is core; `immutables` is optional (extras `immutables`).
- **Compat boundary**: MapBackend selection lives in `di_effect_compat.map_backend`; core depends on compat directly (ADR-032).
- **Project Standard**: Use `di_effect_compat.attrs.frozen` for simple value objects; no dataclasses (see [guidelines.md](../../rules/guidelines.md)).
- **Dependency reuse**: Prefer mature packages in `pyproject.toml`; avoid bespoke frameworks.
- **Dependency Versions**: Version ranges and extras SSOT in [pyproject.toml](../../../pyproject.toml).

**Continued**:

- **SSOT**: Compatibility and dependency policy are referenced here, not duplicated.

______________________________________________________________________

## Decision

**Selected Approach**: MapBackend uses a unified interface with auto selection (immutables fast path, pyrsistent fallback) and a strict semantics contract.

**Notes**:

- Selection logic is implemented in `di_effect_compat.map_backend` (ADR-032).
- Core code imports the compat selector directly; compat is the public import path.

### Key Properties Coverage

| Invariant            | How the design guarantees it                          |
| -------------------- | ----------------------------------------------------- |
| Stable semantics     | Shared contract + parity tests (Appendix A2)          |
| Deterministic choice | Cached selection per process (Compatibility Strategy) |

### Key Object Mapping - SSOT

| Component      | Data Structure               | Rationale                                |
| -------------- | ---------------------------- | ---------------------------------------- |
| MapBackend API | Protocol + Mapping interface | Consistent map semantics across backends |
| Fast path      | `immutables.Map`             | High-performance HAMT map                |
| Fallback       | `pyrsistent.pmap`            | Pure-Python deterministic fallback       |
| Diagnostics    | MapBackend payload           | Detect backend drift across nodes        |

______________________________________________________________________

## Rationale

### Single Backend Only

- **Strengths**: Simpler code and fewer tests.
- **Constraints**: C-extension availability makes it unreliable across environments.

### Dual-path MapBackend - Selected

- **Strengths**: Performance where available, safe fallback where not.
- **Constraints**: Requires parity tests and explicit selection wiring.

______________________________________________________________________

## Selection Guidance

- Use `map_backend()` for all core maps; never instantiate backend classes directly.
- Do not rely on iteration order; sort when deterministic output is needed.
- Use `select_map_backend()` to pin a backend explicitly and pass the selection
  into `map_backend()`/`map_backend_info()`; global selection is removed.

### Derivation Steps - From Invariants to Design

1. Deterministic choice -> explicit selection per injector or call.
1. Semantics parity -> shared contract + property tests.

______________________________________________________________________

## Architecture Boundary

```mermaid
%%{init: {"theme": "neutral", "flowchart": {"nodeSpacing": 24, "rankSpacing": 28, "padding": 4, "curve": "basis", "htmlLabels": true}, "themeVariables": {"fontSize": "12px"}}}%%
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

**Isolation Mechanism**: Core code depends on the compat MapBackend selector; backend choice is hidden behind the compat boundary.

______________________________________________________________________

## Impact Assessment

### Advantages

- **Performance**: Fast path when available.
- **Portability**: Safe fallback for environments without C extensions.
- **Observability**: Backend diagnostics detect drift across nodes.

### Risks and Mitigations

| Risk                       | Impact                                      | Level  | Mitigation                          |
| -------------------------- | ------------------------------------------- | ------ | ----------------------------------- |
| C extension unavailable    | Fast path unavailable or slower performance | High   | Auto fallback + CI wheel validation |
| Semantic drift             | Inconsistent behavior                       | Medium | Parity/property tests               |
| Backend drift across nodes | Performance variance                        | Medium | Diagnostics payload + startup logs  |

**Acceptance**: Implementation stage only.

1. Auto selection is cached and deterministic.
1. Parity tests cover MapBackend semantics.
1. Diagnostics payload is exposed in observability hooks.

______________________________________________________________________

## Compatibility Strategy

**Dual-path strategy**:

- **Fast path**: `immutables.Map` when installed via extras.
- **Fallback path**: `pyrsistent.pmap` when the C extension is unavailable.
- **Fail-fast rule**: `pyrsistent` and `pyrsistent.typing` are required; missing them is a hard error.
- **Unified interface**: `MapBackend` Protocol with consistent semantics (Appendix A2).
- **Selection rule**: Auto selection happens per call; explicit selection passed in to avoid global state.
- **Compat location**: Selector implementation lives in `di_effect_compat.map_backend`; core imports compat directly.

______________________________________________________________________

## Alternatives

| Option             | Assessment                    | Conclusion  |
| ------------------ | ----------------------------- | ----------- |
| Always pyrsistent  | Slower hot-path performance   | Not adopted |
| Always immutables  | C-extension availability risk | Not adopted |
| Custom map backend | Higher maintenance cost       | Not adopted |

______________________________________________________________________

## References

- **ADR-001**: Immutability for core data structures
- **ADR-011**: Observability strategy
- **ADR-012**: Thread safety strategy
- **ADR-027**: Hook contracts and event taxonomy
- **ADR-032**: Compatibility base boundary
- immutables: https://github.com/MagicStack/immutables
- pyrsistent: https://pyrsistent.readthedocs.io/

______________________________________________________________________

## Appendix

### A1. MapBackend selection sketch - illustrative

```python
from typing import Any, Callable, Iterable, Optional, Tuple
from typing_extensions import Protocol
from collections.abc import Mapping

class MapBackend(Protocol):
    # Mapping methods are required; concrete implementations inherit Mapping.
    def get(self, key: Any, default: Any = None) -> Any:
        raise NotImplementedError('MapBackend.get must be implemented')

    def set(self, key: Any, value: Any) -> 'MapBackend':
        raise NotImplementedError('MapBackend.set must be implemented')

    def delete(self, key: Any) -> 'MapBackend':
        raise NotImplementedError('MapBackend.delete must be implemented')

    def update(self, values: Mapping[Any, Any]) -> 'MapBackend':
        raise NotImplementedError('MapBackend.update must be implemented')

    def items(self) -> Iterable[Tuple[Any, Any]]:
        raise NotImplementedError('MapBackend.items must be implemented')

    def to_dict(self) -> dict:
        raise NotImplementedError('MapBackend.to_dict must be implemented')

    def __contains__(self, key: Any) -> bool:
        raise NotImplementedError('MapBackend.__contains__ must be implemented')

    def __getitem__(self, key: Any) -> Any:
        raise NotImplementedError('MapBackend.__getitem__ must be implemented')

    def __iter__(self) -> Iterable[Any]:
        raise NotImplementedError('MapBackend.__iter__ must be implemented')

    def __len__(self) -> int:
        raise NotImplementedError('MapBackend.__len__ must be implemented')

class _ImmutablesBackend(Mapping[Any, Any]):
    def __init__(self, data: Any) -> None:
        self._data = data # immutables.Map

    def get(self, key: Any, default: Any = None) -> Any:
        return self._data.get(key, default)

    def set(self, key: Any, value: Any) -> 'MapBackend':
        return _ImmutablesBackend(self._data.set(key, value))

    def delete(self, key: Any) -> 'MapBackend':
        return _ImmutablesBackend(self._data.delete(key))

    def update(self, values: Mapping[Any, Any]) -> 'MapBackend':
        return _ImmutablesBackend(self._data.update(values))

    def items(self) -> Iterable[Tuple[Any, Any]]:
        return self._data.items()

    def to_dict(self) -> dict:
        return dict(self._data)

    def __contains__(self, key: Any) -> bool:
        return key in self._data

    def __getitem__(self, key: Any) -> Any:
        return self._data[key]

    def __iter__(self) -> Iterable[Any]:
        return iter(self._data)

    def __len__(self) -> int:
        return len(self._data)

class _PyrsistentBackend(Mapping[Any, Any]):
    def __init__(self, data: Any) -> None:
        self._data = data # pyrsistent.pmap

    def get(self, key: Any, default: Any = None) -> Any:
        return self._data.get(key, default)

    def set(self, key: Any, value: Any) -> 'MapBackend':
        return _PyrsistentBackend(self._data.set(key, value))

    def delete(self, key: Any) -> 'MapBackend':
        return _PyrsistentBackend(self._data.remove(key))

    def update(self, values: Mapping[Any, Any]) -> 'MapBackend':
        return _PyrsistentBackend(self._data.update(values))

    def items(self) -> Iterable[Tuple[Any, Any]]:
        return self._data.items()

    def to_dict(self) -> dict:
        return dict(self._data)

    def __contains__(self, key: Any) -> bool:
        return key in self._data

    def __getitem__(self, key: Any) -> Any:
        return self._data[key]

    def __iter__(self) -> Iterable[Any]:
        return iter(self._data)

    def __len__(self) -> int:
        return len(self._data)

_BackendFactory = Callable[[Optional[Mapping[str, object]]], MapBackend]
_BACKEND_FACTORY: Optional[_BackendFactory] = None
_BACKEND_INFO: Optional[dict] = None

def _select_backend(mode: str) -> Tuple[_BackendFactory, dict]:
    if mode not in ('auto', 'immutables', 'pyrsistent'):
        raise ValueError('mode must be auto/immutables/pyrsistent')
    if mode in ('auto', 'immutables'):
        try:
            from immutables import Map
            return (
                lambda values=None: _ImmutablesBackend(Map(values or {})),
                {'mode': mode, 'selected': 'immutables'},
            )
        except (ImportError, OSError):
            if mode == 'immutables':
                raise
    from pyrsistent import pmap
    return (
        lambda values=None: _PyrsistentBackend(pmap(values or {})),
        {'mode': mode, 'selected': 'pyrsistent'},
    )

def map_backend(
    values: Optional[Mapping[str, object]] = None,
    *,
    mode: str = 'auto',
    selection: Optional[MapBackendSelection] = None,
) -> MapBackend:
    if selection is not None:
        return selection.factory(values)
    factory, _ = _select_backend(mode)
    return factory(values)

def map_backend_info(
    *,
    mode: str = 'auto',
    selection: Optional[MapBackendSelection] = None,
) -> dict:
    if selection is not None:
        return dict(selection.info)
    _, info = _select_backend(mode)
    return dict(info)

def select_map_backend(mode: str) -> MapBackendSelection:
    factory, info = _select_backend(mode)
    return MapBackendSelection(factory=factory, info=info)

def set_map_backend_mode(mode: str) -> dict:
    raise RuntimeError('Global map backend selection was removed.')

def reset_map_backend_selection() -> None:
    raise RuntimeError('Global map backend selection was removed.')
```

### A2. MapBackend semantics contract - SSOT

- `get(key, default)`: returns `default` when missing.
- `__getitem__(key)`: raises `KeyError` when missing.
- `__contains__(key)`: semantics match `get` (present -> True).
- `__iter__()`: yields keys; order is not guaranteed.
- `__len__()`: returns the number of entries.
- `set(key, value)`: returns a new backend instance; original is unchanged.
- `delete(key)`: raises `KeyError` when key is missing.
- `update(values)`: returns a new backend instance with provided values.

**Continued**:

- `items()`: returns `(key, value)` iterator; order is not guaranteed.
- `to_dict()`: returns a shallow dict copy of the backend data.

**Parity assertions**:

- Immutability: `m2 = m1.set(k, v)` does not change `m1.items()`.
- Update immutability: `m2 = m1.update({...})` does not change `m1.items()`.
- Functional equivalence: `dict(m.items())` matches by key across backends.
- Delete semantics: `delete(missing)` raises `KeyError`.

### A3. Backend diagnostics payload

```python
payload = {
    'map_backend': {
    'mode': 'auto',
    'selected': 'immutables',
    'version': '0.19',
},
    'registry_version': 42,
}
```

### B. Performance and Test Results

**Test Environment**:

- System baseline (historical): Python 3.6.13, conda env, immutables C extension available.
- Micro performance check (this update): Python 3.6.13, conda env (test-py36), immutables/pyrsistent available.
- Hardware and OS (this update): Windows 11 Pro Education 10.0.26100 64-bit.
- CPU and memory (this update): Intel Core i5-14600KF; RAM 31.79 GB.

**Reproduction Steps**:

- Python 3.6 dependency install (fallback path): ENV-12
- Fast path dependency: ENV-13
- Micro performance check (Python 3.6): run the MapBackend performance harness with size=1000, loops=50000, repeats=15.

**Statistics**: median; 50,000 ops/run x 15 repeats, single-threaded.

**Micro performance summary** (unit: us/op, median):

| Operation               | Time (us/op, median) | Notes              |
| ----------------------- | -------------------: | ------------------ |
| `dict.copy() + update`  |                8.512 | baseline           |
| `immutables.Map.set()`  |                0.216 | HAMT + C extension |
| `pyrsistent.pmap.set()` |                1.628 | pure Python        |

**Notes**:

- Numbers vary by hardware and environment; re-run in local Python 3.6.
- System-level targets are validated during implementation.

______________________________________________________________________

## Version History

| Version | Date       | Change                                                      |
| ------- | ---------- | ----------------------------------------------------------- |
| 1.5     | 2026-02-20 | Add explicit backend selection and reset helpers            |
| 1.4     | 2026-02-13 | Require pyrsistent typing surface; missing deps fail fast   |
| 1.3     | 2026-01-28 | Rename compat module to map_backend; remove backends naming |
| 1.2     | 2026-01-26 | Remove core re-export requirement                           |
| 1.1     | 2026-01-26 | Add compat boundary ownership and re-export                 |
| 1.0     | 2026-01-26 | Initial version                                             |
