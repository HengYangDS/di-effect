---
Status: stable
Date: 2026-04-14
---

# ADR-029 Appendix

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR-029](../adr-029-mapbackend-strategy.md)

---

## MapBackend selection sketch - illustrative

```python
from typing import Any, Callable, Iterable, Optional, Tuple
from typing_extensions import Protocol
from collections.abc import Mapping


class MapBackend(Protocol):
    # Mapping methods are required; concrete implementations inherit Mapping.
    def get(self, key: Any, default: Any = None) -> Any:
        raise NotImplementedError("MapBackend.get must be implemented")

    def set(self, key: Any, value: Any) -> "MapBackend":
        raise NotImplementedError("MapBackend.set must be implemented")

    def delete(self, key: Any) -> "MapBackend":
        raise NotImplementedError("MapBackend.delete must be implemented")

    def update(self, values: Mapping[Any, Any]) -> "MapBackend":
        raise NotImplementedError("MapBackend.update must be implemented")

    def items(self) -> Iterable[Tuple[Any, Any]]:
        raise NotImplementedError("MapBackend.items must be implemented")

    def to_dict(self) -> dict:
        raise NotImplementedError("MapBackend.to_dict must be implemented")

    def __contains__(self, key: Any) -> bool:
        raise NotImplementedError("MapBackend.__contains__ must be implemented")

    def __getitem__(self, key: Any) -> Any:
        raise NotImplementedError("MapBackend.__getitem__ must be implemented")

    def __iter__(self) -> Iterable[Any]:
        raise NotImplementedError("MapBackend.__iter__ must be implemented")

    def __len__(self) -> int:
        raise NotImplementedError("MapBackend.__len__ must be implemented")


class _ImmutablesBackend(Mapping[Any, Any]):
    def __init__(self, data: Any) -> None:
        self._data = data  # immutables.Map

    def get(self, key: Any, default: Any = None) -> Any:
        return self._data.get(key, default)

    def set(self, key: Any, value: Any) -> "MapBackend":
        return _ImmutablesBackend(self._data.set(key, value))

    def delete(self, key: Any) -> "MapBackend":
        return _ImmutablesBackend(self._data.delete(key))

    def update(self, values: Mapping[Any, Any]) -> "MapBackend":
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
        self._data = data  # pyrsistent-backed persistent map

    def get(self, key: Any, default: Any = None) -> Any:
        return self._data.get(key, default)

    def set(self, key: Any, value: Any) -> "MapBackend":
        return _PyrsistentBackend(self._data.set(key, value))

    def delete(self, key: Any) -> "MapBackend":
        return _PyrsistentBackend(self._data.remove(key))

    def update(self, values: Mapping[Any, Any]) -> "MapBackend":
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


def _build_pyrsistent_backend(values: Mapping[str, object]) -> Any:
    # Illustrative placeholder for the pyrsistent-backed persistent-map constructor.
    raise NotImplementedError


def _select_backend(mode: str) -> Tuple[_BackendFactory, dict]:
    if mode not in ("auto", "immutables", "pyrsistent"):
        raise ValueError("mode must be auto/immutables/pyrsistent")
    if mode in ("auto", "immutables"):
        try:
            from immutables import Map

            return (
                lambda values=None: _ImmutablesBackend(Map(values or {})),
                {"mode": mode, "selected": "immutables"},
            )
        except (ImportError, OSError):
            if mode == "immutables":
                raise
    return (
        lambda values=None: _PyrsistentBackend(_build_pyrsistent_backend(values or {})),
        {"mode": mode, "selected": "pyrsistent"},
    )


def map_backend(
    values: Optional[Mapping[str, object]] = None,
    *,
    mode: str = "auto",
    selection: Optional[MapBackendSelection] = None,
) -> MapBackend:
    if selection is not None:
        return selection.factory(values)
    factory, _ = _select_backend(mode)
    return factory(values)


def map_backend_info(
    *,
    mode: str = "auto",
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
    raise RuntimeError("Global map backend selection was removed.")


def reset_map_backend_selection() -> None:
    raise RuntimeError("Global map backend selection was removed.")
```

### MapBackend semantics contract - SSOT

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

### Backend diagnostics payload

```python
payload = {
    "map_backend": {
        "mode": "auto",
        "selected": "immutables",
        "version": "0.19",
    },
    "registry_version": 42,
}
```

### Performance and Test Results

**Test Environment**:

- System baseline (historical): retired compatibility runtime, immutables C extension available.
- Micro performance check (this update): retired compatibility runtime and lane,
  immutables/pyrsistent available.
- Hardware and OS (this update): Windows 11 Pro Education 10.0.26100 64-bit.
- CPU and memory (this update): Intel Core i5-14600KF; RAM 31.79 GB.

**Reproduction Steps**:

- Retired compatibility dependency install (fallback path):
  [ENV-12](../../../guides/reference/runbook-registry.md)
- Fast path dependency: [ENV-13](../../../guides/reference/runbook-registry.md)
- Micro performance check (retired compatibility runtime): run the MapBackend performance harness
  with size=1000, loops=50000, repeats=15.

**Statistics**: median; 50,000 ops/run x 15 repeats, single-threaded.

**Micro performance summary** (unit: us/op, median):

| Operation                 | Time (us/op, median) | Notes              |
| ------------------------- | -------------------: | ------------------ |
| `dict.copy() + update`    |                8.512 | baseline           |
| `immutables.Map.set()`    |                0.216 | HAMT + C extension |
| `pyrsistent-backed set()` |                1.628 | pure Python        |

**Notes**:

- Numbers vary by hardware and environment; re-run in the active local runtime.
- System-level targets are validated during implementation.
