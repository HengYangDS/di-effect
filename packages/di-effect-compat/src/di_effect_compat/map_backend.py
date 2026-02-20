"""Persistent map backend selection for compat.

Responsibility: Select and adapt a persistent mapping backend so map semantics stay stable.
Usage: Use when creating persistent maps for shared state.
Boundary: No business logic or persistence policy.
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
# Dependency Guard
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
    'reset_map_backend_selection',
    'set_map_backend_mode',
]

# ============================================================================
# Types and Constants
# ============================================================================

KMap = TypeVar('KMap')
V = TypeVar('V')
D = TypeVar('D')
_BackendFactory = Callable[
    [Optional[TypingMapping[KMap, V]]],
    'MapBackend[KMap, V]',
]
_MISSING = object()
_IMMUTABLES_EXCEPTIONS = (ImportError, OSError)

if TYPE_CHECKING:
    PMap = pyrsistent.typing.PMap
    MapData = Union[TypingMapping[KMap, V], PMap[KMap, V]]
else:
    MapData = MappingABC

# ============================================================================
# Protocols
# ============================================================================


class MapBackend(Protocol[KMap, V]):
    """Protocol for the stable MapBackend interface.

    Notes:
        Centralizes backend contracts so core code stays backend-agnostic.
    """

    @overload
    def get(self, key: KMap) -> Optional[V]: ...  # pragma: no cover

    @overload
    def get(self, key: KMap, default: D) -> Union[V, D]: ...  # pragma: no cover

    def get(self, key: KMap, default: object = _MISSING) -> object:
        """Return the value for a key, falling back to the default."""

    def set(self, key: KMap, value: V) -> 'MapBackend[KMap, V]':
        """Return a new backend with the key set."""

    def delete(self, key: KMap) -> 'MapBackend[KMap, V]':
        """Return a new backend with the key removed."""

    def update(self, values: TypingMapping[KMap, V]) -> 'MapBackend[KMap, V]':
        """Return a new backend updated with provided values."""

    def items(self) -> TypingItemsView[KMap, V]:
        """Return an iterable over key/value pairs."""

    def __contains__(self, key: object) -> bool:
        """Return True if the key is present."""

    def __getitem__(self, key: KMap) -> V:
        """Return the value for a key or raise KeyError."""

    def __iter__(self) -> TypingIterator[KMap]:
        """Return an iterator over keys."""

    def __len__(self) -> int:
        """Return the number of entries."""

    def to_dict(self) -> dict:
        """Return a shallow dict copy of the backend data."""


# ============================================================================
# Public API
# ============================================================================


def map_backend(
    values: Optional[TypingMapping[KMap, V]] = None, mode: str = 'auto'
) -> MapBackend[KMap, V]:
    """Create a MapBackend from optional values.

    Args:
        values: Initial values to load.
        mode: Backend mode ('auto', 'immutables', or 'pyrsistent').
    Returns:
        MapBackend instance.
    Notes:
        Auto mode selects the first available backend and caches the choice.
    Examples:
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
    Notes:
        Auto mode triggers backend selection if none has occurred yet.
    Examples:
        >>> map_backend_info()
    """
    global _BACKEND_FACTORY, _BACKEND_INFO

    if _BACKEND_INFO is None or _BACKEND_FACTORY is None:
        _BACKEND_FACTORY, _BACKEND_INFO = _select_backend('auto')
    return dict(_BACKEND_INFO or {})


def set_map_backend_mode(mode: str) -> dict:
    """Set the default backend selection for map_backend().

    Args:
        mode: Backend mode ('auto', 'immutables', or 'pyrsistent').
    Returns:
        Dict describing the selected backend.
    Notes:
        This updates the cached backend factory used by map_backend() when
        called without an explicit mode.
    Examples:
        >>> set_map_backend_mode('pyrsistent')
    """
    global _BACKEND_FACTORY, _BACKEND_INFO  # noqa: PLW0603

    factory, info = _select_backend(mode)
    _BACKEND_FACTORY = factory
    _BACKEND_INFO = info
    return dict(info)


def reset_map_backend_selection() -> None:
    """Reset cached backend selection for map_backend()."""
    global _BACKEND_FACTORY, _BACKEND_INFO  # noqa: PLW0603

    _BACKEND_FACTORY = None
    _BACKEND_INFO = None


# ============================================================================
# Private Helpers
# ============================================================================


@attrs.frozen
class _MapBackend(Generic[KMap, V], MappingABC):
    """Persistent map wrapper to keep backend selection out of call sites."""

    _data: MapData = attrs.field(factory=pyrsistent.pmap)
    _delete: Optional[Callable[[KMap], MapData]] = attrs.field(init=False, repr=False)

    def __attrs_post_init__(self) -> None:
        delete = getattr(self._data, 'delete', None)
        if delete is None:
            delete = getattr(self._data, 'remove', None)
        object.__setattr__(self, '_delete', cast(Optional[Callable[[KMap], MapData]], delete))

    @overload
    def get(self, key: KMap) -> Optional[V]: ...  # pragma: no cover

    @overload
    def get(self, key: KMap, default: D) -> Union[V, D]: ...  # pragma: no cover

    def get(self, key: KMap, default: object = _MISSING) -> object:
        if default is _MISSING:
            return self._data.get(key)
        return self._data.get(key, default)

    def set(self, key: KMap, value: V) -> '_MapBackend[KMap, V]':
        return cast(_MapBackend[KMap, V], _MapBackend(self._data.set(key, value)))

    def delete(self, key: KMap) -> '_MapBackend[KMap, V]':
        if self._delete is None:
            raise TypeError('MapBackend data does not support delete or remove')
        return cast(_MapBackend[KMap, V], _MapBackend(self._delete(key)))

    def update(self, values: TypingMapping[KMap, V]) -> '_MapBackend[KMap, V]':
        return cast(_MapBackend[KMap, V], _MapBackend(self._data.update(values)))

    def items(self) -> TypingItemsView[KMap, V]:
        return cast(TypingItemsView[KMap, V], self._data.items())

    def __contains__(self, key: object) -> bool:
        return key in self._data

    def __getitem__(self, key: KMap) -> V:
        return self._data[key]

    def __iter__(self) -> TypingIterator[KMap]:
        return iter(self._data)

    def __len__(self) -> int:
        return len(self._data)

    def to_dict(self) -> dict:
        return dict(self._data)


def _select_backend(
    mode: str,
) -> Tuple[Callable[[Optional[TypingMapping[KMap, V]]], MapBackend[KMap, V]], dict]:
    """Select backend."""
    if mode not in ('auto', 'immutables', 'pyrsistent'):
        raise ValueError('mode must be auto, immutables, or pyrsistent')

    if mode in ('auto', 'immutables'):
        try:
            import immutables

            def immutables_factory(
                values: Optional[TypingMapping[KMap, V]] = None,
            ) -> MapBackend[KMap, V]:
                data = values if values is not None else {}
                return cast(MapBackend[KMap, V], _MapBackend(immutables.Map(data)))

            info = {
                'mode': mode,
                'selected': 'immutables',
                'version': getattr(immutables, '__version__', None),
            }
            return immutables_factory, info
        except _IMMUTABLES_EXCEPTIONS:
            if mode == 'immutables':
                raise

    def pyrsistent_factory(
        values: Optional[TypingMapping[KMap, V]] = None,
    ) -> MapBackend[KMap, V]:
        data = values if values is not None else {}
        return cast(MapBackend[KMap, V], _MapBackend(pyrsistent.pmap(data)))

    info = {
        'mode': mode,
        'selected': 'pyrsistent',
        'version': getattr(pyrsistent, '__version__', None),
    }
    return pyrsistent_factory, info


# ============================================================================
# Module State
# ============================================================================

_BACKEND_FACTORY = None  # type: Optional[_BackendFactory]
_BACKEND_INFO = None  # type: Optional[dict]
