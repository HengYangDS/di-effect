"""Persistent map backend selection for compat.

Responsibility: Select and adapt a persistent mapping backend so map semantics stay stable.
Usage: Use when creating persistent maps for shared state.
Boundary: No business logic or persistence policy.
"""

# ============================================================================
# Imports
# ============================================================================

import functools
from collections.abc import Mapping as MappingABC
from typing import Callable
from typing import Generic
from typing import ItemsView as TypingItemsView
from typing import Iterator as TypingIterator
from typing import KeysView as TypingKeysView
from typing import Mapping as TypingMapping
from typing import NoReturn
from typing import Optional
from typing import Tuple
from typing import TypeVar
from typing import Union
from typing import ValuesView as TypingValuesView
from typing import cast
from typing import overload

from typing_extensions import Protocol

import di_effect_compat.runtime.attrs as attrs
from di_effect_compat.typing.dynamic import DynamicValue

# ============================================================================
# Types and Constants
# ============================================================================

_KMap = TypeVar('_KMap')
_V = TypeVar('_V')
_D = TypeVar('_D')
MapBackendFactory = Callable[
    [Optional[TypingMapping[_KMap, _V]]],
    'MapBackend[_KMap, _V]',
]
_IMMUTABLES_EXCEPTIONS = (ImportError, OSError)

# ============================================================================
# Public API
# ============================================================================


class MapBackend(Protocol[_KMap, _V]):
    """Protocol for the stable MapBackend interface."""

    @overload
    def get(self, key: _KMap) -> Optional[_V]:
        """Return the value for a key or None when missing."""

    @overload
    def get(self, key: _KMap, default: _D) -> Union[_V, _D]:
        """Return the value for a key or the provided default."""

    def get(self, key: _KMap, default: object = None) -> object:
        """Return the value for a key, falling back to the default."""

    def set(self, key: _KMap, value: _V) -> 'MapBackend[_KMap, _V]':
        """Return a new backend with the key set."""

    def delete(self, key: _KMap) -> 'MapBackend[_KMap, _V]':
        """Return a new backend with the key removed."""

    def update(
        self,
        values: Union[TypingMapping[_KMap, _V], 'MapBackend[_KMap, _V]'],
    ) -> 'MapBackend[_KMap, _V]':
        """Return a new backend updated with provided values."""

    def items(self) -> TypingItemsView[_KMap, _V]:
        """Return an iterable over key/value pairs."""

    def keys(self) -> TypingKeysView[_KMap]:
        """Return an iterable over keys."""
        ...

    def values(self) -> TypingValuesView[_V]:
        """Return an iterable over values."""
        ...

    def __contains__(self, key: object) -> bool:
        """Return True if the key is present."""

    def __getitem__(self, key: _KMap) -> _V:
        """Return the value for a key or raise KeyError."""

    def __iter__(self) -> TypingIterator[_KMap]:
        """Return an iterator over keys."""

    def __len__(self) -> int:
        """Return the number of entries."""

    def to_dict(self) -> dict:
        """Return a shallow dict copy of the backend data."""


@attrs.frozen
class MapBackendSelection(Generic[_KMap, _V]):
    """Selected backend factory with metadata."""

    factory: MapBackendFactory[_KMap, _V]
    info: dict


def map_backend(
    values: Optional[TypingMapping[_KMap, _V]] = None,
    *,
    mode: str = 'auto',
    selection: Optional[MapBackendSelection[_KMap, _V]] = None,
) -> MapBackend[_KMap, _V]:
    """Create a MapBackend from optional values."""
    if values is not None and _is_map_backend(values):
        return cast(MapBackend[_KMap, _V], values)
    if selection is not None:
        return selection.factory(values)
    factory, _ = _select_backend(mode)
    return factory(values)


def map_backend_info(
    *,
    mode: str = 'auto',
    selection: Optional[MapBackendSelection] = None,
) -> dict:
    """Return metadata about the selected backend."""
    if selection is not None:
        return dict(selection.info)
    _, info = _select_backend(mode)
    return dict(info)


def map_backend_info_for(selection: MapBackendSelection) -> dict:
    """Return metadata for an explicit backend selection."""
    return dict(selection.info)


def select_map_backend(mode: str) -> MapBackendSelection[_KMap, _V]:
    """Return a backend selection without mutating global cache."""
    factory, info = _select_backend(mode)
    return cast(MapBackendSelection[_KMap, _V], MapBackendSelection(factory=factory, info=info))


def set_map_backend_mode(mode: str) -> NoReturn:
    """Set the default backend selection for map_backend()."""
    del mode
    raise RuntimeError(
        'Global map backend selection was removed. '
        'Use select_map_backend(...) and pass selection to map_backend().'
    )


def reset_map_backend_selection() -> None:
    """Reset cached backend selection for map_backend()."""
    raise RuntimeError('Global map backend selection was removed; nothing to reset.')


# ============================================================================
# Private Helpers
# ============================================================================


def _load_pyrsistent() -> DynamicValue:
    """Import pyrsistent or raise an explicit ImportError."""
    try:
        import pyrsistent

        return cast(DynamicValue, pyrsistent)
    except ImportError as exc:
        raise ImportError(
            'pyrsistent is required by di_effect_compat.runtime.map_backend; '
            'install a supported pyrsistent version.'
        ) from exc


def _build_backend_info(*, mode: str, selected: str, version: Optional[str]) -> dict:
    """Build backend metadata payload."""
    return {
        'mode': mode,
        'selected': selected,
        'version': version,
    }


def _immutables_factory(
    values: Optional[TypingMapping[_KMap, _V]] = None,
) -> MapBackend[_KMap, _V]:
    """Build a MapBackend using immutables.Map."""
    immutables = _load_immutables()
    data = values if values is not None else {}
    return cast(MapBackend[_KMap, _V], _MapBackend(immutables.Map(data)))


def _pyrsistent_factory(
    values: Optional[TypingMapping[_KMap, _V]] = None,
) -> MapBackend[_KMap, _V]:
    """Build a MapBackend using pyrsistent.pmap."""
    pyrsistent = _load_pyrsistent()
    data = values if values is not None else {}
    return cast(MapBackend[_KMap, _V], _MapBackend(pyrsistent.pmap(data)))


def _empty_persistent_map() -> DynamicValue:
    """Return the default persistent map instance."""
    return _load_pyrsistent().pmap()


@attrs.frozen
class _MapBackend(MappingABC[_KMap, _V]):
    """Persistent map wrapper to keep backend selection out of call sites."""

    _data: DynamicValue = attrs.field(factory=_empty_persistent_map)
    _delete: Optional[Callable[[_KMap], object]] = attrs.field(
        init=False,
        repr=False,
        eq=False,
    )

    def __attrs_post_init__(self) -> None:
        delete = getattr(self._data, 'delete', None)
        if delete is None:
            delete = getattr(self._data, 'remove', None)
        object.__setattr__(self, '_delete', cast(Optional[Callable[[_KMap], object]], delete))

    @overload
    def get(self, key: _KMap) -> Optional[_V]:
        """Return the value for a key or None when missing."""

    @overload
    def get(self, key: _KMap, default: _D) -> Union[_V, _D]:
        """Return the value for a key or the provided default."""

    def get(self, key: _KMap, default: object = None) -> object:
        """Return the value for a key, falling back to the default."""
        return self._data.get(key, default)

    def set(self, key: _KMap, value: _V) -> '_MapBackend[_KMap, _V]':
        """Return a new backend with the key set."""
        return cast(_MapBackend[_KMap, _V], _MapBackend(self._data.set(key, value)))

    def delete(self, key: _KMap) -> '_MapBackend[_KMap, _V]':
        """Return a new backend with the key removed."""
        if self._delete is None:
            raise TypeError('MapBackend data does not support delete or remove')
        if key not in self._data:
            raise KeyError(key)
        return cast(_MapBackend[_KMap, _V], _MapBackend(self._delete(key)))

    def update(self, values: TypingMapping[_KMap, _V]) -> '_MapBackend[_KMap, _V]':
        """Return a new backend updated with provided values."""
        if _is_map_backend(values):
            values = cast(MapBackend[_KMap, _V], values).to_dict()
        return cast(_MapBackend[_KMap, _V], _MapBackend(self._data.update(values)))

    def items(self) -> TypingItemsView[_KMap, _V]:
        """Return an iterable over key/value pairs."""
        return cast(TypingItemsView[_KMap, _V], self._data.items())

    def keys(self) -> TypingKeysView[_KMap]:
        """Return an iterable over keys."""
        return cast(TypingKeysView[_KMap], self._data.keys())

    def values(self) -> TypingValuesView[_V]:
        """Return an iterable over values."""
        return cast(TypingValuesView[_V], self._data.values())

    def __contains__(self, key: object) -> bool:
        return key in self._data

    def __getitem__(self, key: _KMap) -> _V:
        return cast(_V, self._data[key])

    def __iter__(self) -> TypingIterator[_KMap]:
        return iter(self._data)

    def __len__(self) -> int:
        return len(self._data)

    def to_dict(self) -> dict:
        """Return a shallow dict copy of the backend data."""
        return dict(self._data)


@functools.lru_cache(maxsize=3)
def _select_backend(
    mode: str,
) -> Tuple[Callable[[Optional[TypingMapping[_KMap, _V]]], MapBackend[_KMap, _V]], dict]:
    """Select backend."""
    if mode not in ('auto', 'immutables', 'pyrsistent'):
        raise ValueError('mode must be auto, immutables, or pyrsistent')

    if mode in ('auto', 'immutables'):
        try:
            immutables = _load_immutables()
            info = _build_backend_info(
                mode=mode,
                selected='immutables',
                version=getattr(immutables, '__version__', None),
            )
            return _immutables_factory, info
        except _IMMUTABLES_EXCEPTIONS:
            if mode == 'immutables':
                raise

    version = None
    try:
        import importlib.metadata as metadata

        version = metadata.version('pyrsistent')
    except (ImportError, AttributeError):
        version = getattr(_load_pyrsistent(), '__version__', None)

    info = _build_backend_info(
        mode=mode,
        selected='pyrsistent',
        version=version,
    )
    return _pyrsistent_factory, info


def _load_immutables() -> DynamicValue:
    """Import immutables or raise an explicit ImportError."""
    try:
        return cast(DynamicValue, __import__('immutables', fromlist=['Map']))
    except ImportError as exc:
        raise ImportError('immutables is required for immutables map mode') from exc


def _is_map_backend(value: object) -> bool:
    """Return True when value already matches the MapBackend protocol."""
    if not isinstance(value, MappingABC):
        return False
    required = ('set', 'delete', 'update', 'to_dict')
    return all(hasattr(value, attr) for attr in required)
