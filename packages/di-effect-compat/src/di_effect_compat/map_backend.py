"""Persistent map backend selection to centralize backend choice (Python 3.6+).

Usage:
    from di_effect_compat.map_backend import map_backend
    backend = map_backend({'k': 'v'})
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from typing import TYPE_CHECKING
from typing import Callable
from typing import Generic
from typing import ItemsView as TypingItemsView
from typing import Iterator as TypingIterator
from typing import Mapping as TypingMapping
from typing import Optional
from typing import Tuple
from typing import TypeVar
from typing import Union
from typing import cast
from typing import overload

import pyrsistent
from typing_extensions import Protocol

from di_effect_compat import attrs

# ============================================================================
# Compatibility
# ============================================================================

try:
    import pyrsistent.typing
except ImportError as exc:
    raise ImportError(
        'pyrsistent.typing is required by di_effect_compat.map_backend; '
        'install a supported pyrsistent version.'
    ) from exc

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'MapBackend',
    'map_backend',
    'map_backend_info',
]

# ============================================================================
# Types
# ============================================================================

K = TypeVar('K')
V = TypeVar('V')
D = TypeVar('D')
_MISSING = object()
if TYPE_CHECKING:
    PMap = pyrsistent.typing.PMap
    MapData = Union[TypingMapping[K, V], PMap[K, V]]
else:
    MapData = MappingABC


# ============================================================================
# Public API
# ============================================================================


class MapBackend(Protocol[K, V]):
    """Protocol for the stable MapBackend interface (ADR-029)."""

    @overload
    def get(self, key: K) -> Optional[V]: ...  # pragma: no cover

    @overload
    def get(self, key: K, default: D) -> Union[V, D]: ...  # pragma: no cover

    def get(self, key: K, default: object = _MISSING) -> object:
        """Return the value for a key, falling back to the default."""

    def set(self, key: K, value: V) -> 'MapBackend[K, V]':
        """Return a new backend with the key set."""

    def delete(self, key: K) -> 'MapBackend[K, V]':
        """Return a new backend with the key removed."""

    def update(self, values: TypingMapping[K, V]) -> 'MapBackend[K, V]':
        """Return a new backend updated with provided values."""

    def items(self) -> TypingItemsView[K, V]:
        """Return an iterable over key/value pairs."""

    def __contains__(self, key: object) -> bool:
        """Return True if the key is present."""

    def __getitem__(self, key: K) -> V:
        """Return the value for a key or raise KeyError."""

    def __iter__(self) -> TypingIterator[K]:
        """Return an iterator over keys."""

    def __len__(self) -> int:
        """Return the number of entries."""

    def to_dict(self) -> dict:
        """Return a shallow dict copy of the backend data."""


def map_backend(
    values: Optional[TypingMapping[K, V]] = None, mode: str = 'auto'
) -> MapBackend[K, V]:
    """Create a MapBackend from optional values.
    Args:
        values: Initial values to load.
        mode: Backend mode ('auto', 'immutables', or 'pyrsistent').
    Returns:
        MapBackend instance.
    Example:
        >>> map_backend({'k': 'v'})
    """
    global _BACKEND_FACTORY, _BACKEND_INFO

    if mode == 'auto':
        if _BACKEND_FACTORY is None:
            _BACKEND_FACTORY, _BACKEND_INFO = _select_backend('auto')
        return _BACKEND_FACTORY(values)

    factory, _ = _select_backend(mode)
    return factory(values)


def map_backend_info() -> dict:
    """Return metadata about the selected backend.
    Returns:
        Dict describing the backend mode and version.
    Example:
        >>> map_backend_info()
    """
    global _BACKEND_FACTORY, _BACKEND_INFO

    if _BACKEND_INFO is None or _BACKEND_FACTORY is None:
        _BACKEND_FACTORY, _BACKEND_INFO = _select_backend('auto')
    return dict(_BACKEND_INFO or {})


# ============================================================================
# Private Helpers
# ============================================================================


@attrs.frozen
class _MapBackend(Generic[K, V], MappingABC):
    """Persistent map wrapper to keep backend selection out of call sites."""

    _data: MapData = attrs.field(factory=pyrsistent.pmap)
    _delete: Optional[Callable[[K], MapData]] = attrs.field(init=False, repr=False)

    def __attrs_post_init__(self) -> None:
        delete = getattr(self._data, 'delete', None)
        if delete is None:
            delete = getattr(self._data, 'remove', None)
        object.__setattr__(self, '_delete', cast(Optional[Callable[[K], MapData]], delete))

    @overload
    def get(self, key: K) -> Optional[V]: ...  # pragma: no cover

    @overload
    def get(self, key: K, default: D) -> Union[V, D]: ...  # pragma: no cover

    def get(self, key: K, default: object = _MISSING) -> object:
        if default is _MISSING:
            return self._data.get(key)
        return self._data.get(key, default)

    def set(self, key: K, value: V) -> '_MapBackend[K, V]':
        return cast(_MapBackend[K, V], _MapBackend(self._data.set(key, value)))

    def delete(self, key: K) -> '_MapBackend[K, V]':
        if self._delete is None:
            raise TypeError('MapBackend data does not support delete or remove')
        return cast(_MapBackend[K, V], _MapBackend(self._delete(key)))

    def update(self, values: TypingMapping[K, V]) -> '_MapBackend[K, V]':
        return cast(_MapBackend[K, V], _MapBackend(self._data.update(values)))

    def items(self) -> TypingItemsView[K, V]:
        return cast(TypingItemsView[K, V], self._data.items())

    def __contains__(self, key: object) -> bool:
        return key in self._data

    def __getitem__(self, key: K) -> V:
        return self._data[key]

    def __iter__(self) -> TypingIterator[K]:
        return iter(self._data)

    def __len__(self) -> int:
        return len(self._data)

    def to_dict(self) -> dict:
        return dict(self._data)


def _select_backend(
    mode: str,
) -> Tuple[Callable[[Optional[TypingMapping[K, V]]], MapBackend[K, V]], dict]:
    if mode not in ('auto', 'immutables', 'pyrsistent'):
        raise ValueError('mode must be auto, immutables, or pyrsistent')

    if mode in ('auto', 'immutables'):
        try:
            import immutables

            def immutables_factory(
                values: Optional[TypingMapping[K, V]] = None,
            ) -> MapBackend[K, V]:
                data = values if values is not None else {}
                return cast(MapBackend[K, V], _MapBackend(immutables.Map(data)))

            info = {
                'mode': mode,
                'selected': 'immutables',
                'version': getattr(immutables, '__version__', None),
            }
            return immutables_factory, info
        except (ImportError, OSError):
            if mode == 'immutables':
                raise

    def pyrsistent_factory(values: Optional[TypingMapping[K, V]] = None) -> MapBackend[K, V]:
        data = values if values is not None else {}
        return cast(MapBackend[K, V], _MapBackend(pyrsistent.pmap(data)))

    info = {
        'mode': mode,
        'selected': 'pyrsistent',
        'version': getattr(pyrsistent, '__version__', None),
    }
    return pyrsistent_factory, info


# ============================================================================
# Module State
# ============================================================================

_BACKEND_FACTORY = None  # type: Optional[Callable[[Optional[TypingMapping[K, V]]], MapBackend[K, V]]]
_BACKEND_INFO = None  # type: Optional[dict]
