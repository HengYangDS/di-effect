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
from typing import Any
from typing import Callable
from typing import Generic
from typing import ItemsView as TypingItemsView
from typing import Iterator as TypingIterator
from typing import Mapping as TypingMapping
from typing import NoReturn
from typing import Optional
from typing import Tuple
from typing import TypeVar
from typing import Union
from typing import cast
from typing import overload

from typing_extensions import Protocol

import di_effect_compat.attrs as attrs  # noqa: PLR0402

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'MapBackend',
    'MapBackendFactory',
    'MapBackendSelection',
    'map_backend',
    'map_backend_info',
    'map_backend_info_for',
    'reset_map_backend_selection',
    'select_map_backend',
    'set_map_backend_mode',
]

# ============================================================================
# Types and Constants
# ============================================================================

KMap = TypeVar('KMap')
V = TypeVar('V')
D = TypeVar('D')
MapBackendFactory = Callable[
    [Optional[TypingMapping[KMap, V]]],
    'MapBackend[KMap, V]',
]
_MISSING = object()
_IMMUTABLES_EXCEPTIONS = (ImportError, OSError)
MapData = Any


@attrs.frozen
class MapBackendSelection(Generic[KMap, V]):
    """Selected backend factory with metadata.

    Attributes:
        factory (MapBackendFactory[KMap, V]): Stored factory.
        info (dict): Stored info.
    """

    factory: MapBackendFactory[KMap, V]
    info: dict


# ============================================================================
# Protocols
# ============================================================================


class MapBackend(Protocol[KMap, V]):
    """Protocol for the stable MapBackend interface.

    Notes:
        Centralizes backend contracts so core code stays backend-agnostic.
    """

    @overload
    def get(self, key: KMap) -> Optional[V]:
        """Return the value for a key or None when missing.

        Args:
            key (KMap): Key to look up.

        Returns:
            Optional[V]: Value for the key or None.
        """

    @overload
    def get(self, key: KMap, default: D) -> Union[V, D]:
        """Return the value for a key or the provided default.

        Args:
            key (KMap): Key to look up.
            default (D): Fallback value.

        Returns:
            Union[V, D]: Value for the key or the default.
        """

    def get(self, key: KMap, default: object = _MISSING) -> object:
        """Return the value for a key, falling back to the default.

        Args:
            key (KMap): Key to look up.
            default (object): Fallback value when missing.

        Returns:
            object: Value for the key or the default.
        """

    def set(self, key: KMap, value: V) -> 'MapBackend[KMap, V]':
        """Return a new backend with the key set.

        Args:
            key (KMap): Key to set.
            value (V): Value to store.

        Returns:
            MapBackend[KMap, V]: Updated backend instance.
        """

    def delete(self, key: KMap) -> 'MapBackend[KMap, V]':
        """Return a new backend with the key removed.

        Args:
            key (KMap): Key to remove.

        Returns:
            MapBackend[KMap, V]: Updated backend instance.
        """

    def update(
        self,
        values: Union[TypingMapping[KMap, V], 'MapBackend[KMap, V]'],
    ) -> 'MapBackend[KMap, V]':
        """Return a new backend updated with provided values.

        Args:
            values (Union[TypingMapping[KMap, V], 'MapBackend[KMap, V]']): Values to merge.

        Returns:
            MapBackend[KMap, V]: Updated backend instance.
        """

    def items(self) -> TypingItemsView[KMap, V]:
        """Return an iterable over key/value pairs.

        Returns:
            TypingItemsView[KMap, V]: Iterable of key/value pairs.
        """

    def __contains__(self, key: object) -> bool:
        """Return True if the key is present.

        Args:
            key (object): Key to check.

        Returns:
            bool: True when the key exists.
        """

    def __getitem__(self, key: KMap) -> V:
        """Return the value for a key or raise KeyError.

        Args:
            key (KMap): Key to look up.

        Returns:
            V: Stored value.
        """

    def __iter__(self) -> TypingIterator[KMap]:
        """Return an iterator over keys.

        Returns:
            TypingIterator[KMap]: Iterator over keys.
        """

    def __len__(self) -> int:
        """Return the number of entries.

        Returns:
            int: Number of entries in the backend.
        """

    def to_dict(self) -> dict:
        """Return a shallow dict copy of the backend data.

        Returns:
            dict: Shallow copy of the backend data.
        """


# ============================================================================
# Public API
# ============================================================================


def map_backend(
    values: Optional[TypingMapping[KMap, V]] = None,
    *,
    mode: str = 'auto',
    selection: Optional[MapBackendSelection[KMap, V]] = None,
) -> MapBackend[KMap, V]:
    """Create a MapBackend from optional values.

    Args:
        values (Optional[TypingMapping[KMap, V]]): Initial values to load.
        mode (str): Backend mode ('auto', 'immutables', or 'pyrsistent').
        selection (Optional[MapBackendSelection[KMap, V]]): Optional explicit backend selection.

    Returns:
        MapBackend[KMap, V]: MapBackend instance.

    Notes:
        Auto mode selects the first available backend each call.




    Examples:
        >>> map_backend({'k': 'v'})
    """
    if values is not None and _is_map_backend(values):
        return cast(MapBackend[KMap, V], values)
    if selection is not None:
        return selection.factory(values)
    factory, _ = _select_backend(mode)
    return factory(values)


def map_backend_info(
    *,
    mode: str = 'auto',
    selection: Optional[MapBackendSelection] = None,
) -> dict:
    """Return metadata about the selected backend.

    Args:
        mode (str): Input mode.
        selection (Optional[MapBackendSelection]): Input selection.

    Returns:
        dict: Dict describing the backend mode and version.

    Notes:
        Auto mode selects the first available backend.




    Examples:
        >>> map_backend_info()
    """
    if selection is not None:
        return dict(selection.info)
    _, info = _select_backend(mode)
    return dict(info)


def map_backend_info_for(selection: MapBackendSelection) -> dict:
    """Return metadata for an explicit backend selection.

    Args:
        selection (MapBackendSelection): Input selection.

    Returns:
        dict: Computed result.
    """
    return dict(selection.info)


def select_map_backend(mode: str) -> MapBackendSelection[KMap, V]:
    """Return a backend selection without mutating global cache.

    Args:
        mode (str): Input mode.

    Returns:
        MapBackendSelection[KMap, V]: Computed result.
    """
    factory, info = _select_backend(mode)
    return _new_map_backend_selection(factory=factory, info=info)


def set_map_backend_mode(mode: str) -> NoReturn:
    """Set the default backend selection for map_backend().

    Args:
        mode (str): Backend mode ('auto', 'immutables', or 'pyrsistent').

    Raises:
        RuntimeError: Global backend selection is not supported.

    Notes:
        Global backend selection was removed; use select_map_backend() and
        pass the selection explicitly.




    Examples:
        >>> set_map_backend_mode('pyrsistent')
    """
    del mode
    raise RuntimeError(
        'Global map backend selection was removed. '
        'Use select_map_backend(...) and pass selection to map_backend().'
    )


def reset_map_backend_selection() -> None:
    """Reset cached backend selection for map_backend().

    Raises:
        RuntimeError: Raised when the operation fails.
    """
    raise RuntimeError('Global map backend selection was removed; nothing to reset.')


# ============================================================================
# Private Helpers
# ============================================================================


def _load_pyrsistent() -> Any:
    """Import pyrsistent or raise an explicit ImportError.

    Returns:
        Any: Imported pyrsistent module.

    Raises:
        ImportError: If pyrsistent is not installed.
    """
    try:
        __import__('pyrsistent.typing', fromlist=['PMap'])
    except ImportError as exc:
        raise ImportError(
            'pyrsistent.typing is required by di_effect_compat.map_backend; '
            'install a supported pyrsistent version.'
        ) from exc
    try:
        return cast(Any, __import__('pyrsistent', fromlist=['pmap']))
    except ImportError as exc:
        raise ImportError(
            'pyrsistent is required by di_effect_compat.map_backend; '
            'install a supported pyrsistent version.'
        ) from exc


def _build_backend_info(*, mode: str, selected: str, version: Optional[str]) -> dict:
    """Build backend metadata payload.

    Args:
        mode (str): Input mode.
        selected (str): Input selected.
        version (Optional[str]): Input version.

    Returns:
        dict: Computed result.
    """
    return {
        'mode': mode,
        'selected': selected,
        'version': version,
    }


def _new_map_backend_selection(
    *,
    factory: MapBackendFactory[KMap, V],
    info: dict,
) -> MapBackendSelection[KMap, V]:
    """Build a selection while keeping attrs-generated init ty-compatible.

    Args:
        factory (MapBackendFactory[KMap, V]): Backend factory for the selection.
        info (dict): Backend metadata payload.

    Returns:
        MapBackendSelection[KMap, V]: Constructed backend selection.
    """
    return cast(
        MapBackendSelection[KMap, V],
        cast(Any, MapBackendSelection)(factory=factory, info=info),
    )


def _new_map_backend(data: MapData) -> '_MapBackend[KMap, V]':
    """Build a backend wrapper while keeping attrs-generated init ty-compatible.

    Args:
        data (MapData): Persistent backend payload to wrap.

    Returns:
        _MapBackend[KMap, V]: Wrapped backend instance.
    """
    return cast(_MapBackend[KMap, V], cast(Any, _MapBackend)(data))


def _immutables_factory(
    values: Optional[TypingMapping[KMap, V]] = None,
) -> MapBackend[KMap, V]:
    """Build a MapBackend using immutables.Map.

    Args:
        values (Optional[TypingMapping[KMap, V]]): Input values.

    Returns:
        MapBackend[KMap, V]: Computed result.
    """
    immutables = _load_immutables()
    data = values if values is not None else {}
    return cast(MapBackend[KMap, V], _new_map_backend(immutables.Map(data)))


def _pyrsistent_factory(
    values: Optional[TypingMapping[KMap, V]] = None,
) -> MapBackend[KMap, V]:
    """Build a MapBackend using pyrsistent.pmap.

    Args:
        values (Optional[TypingMapping[KMap, V]]): Input values.

    Returns:
        MapBackend[KMap, V]: Computed result.
    """
    data = values if values is not None else {}
    return cast(MapBackend[KMap, V], _new_map_backend(_PYRSISTENT.pmap(data)))


def _empty_pyrsistent_map() -> MapData:
    """Return an empty pyrsistent map payload.

    Returns:
        MapData: Empty persistent map instance.
    """
    return _PYRSISTENT.pmap()


@attrs.frozen
class _MapBackend(MappingABC, Generic[KMap, V]):
    """Persistent map wrapper to keep backend selection out of call sites."""

    _data: MapData = attrs.field(factory=_empty_pyrsistent_map)
    _delete: Optional[Callable[[KMap], MapData]] = attrs.field(
        init=False,
        repr=False,
        eq=False,
    )

    def __attrs_post_init__(self) -> None:
        delete = getattr(self._data, 'delete', None)
        if delete is None:
            delete = getattr(self._data, 'remove', None)
        object.__setattr__(self, '_delete', cast(Optional[Callable[[KMap], MapData]], delete))

    @overload
    def get(self, key: KMap) -> Optional[V]:
        """Return the value for a key or None when missing.

        Args:
            key (KMap): Key to look up.

        Returns:
            Optional[V]: Value for the key or None.
        """

    @overload
    def get(self, key: KMap, default: D) -> Union[V, D]:
        """Return the value for a key or the provided default.

        Args:
            key (KMap): Key to look up.
            default (D): Fallback value.

        Returns:
            Union[V, D]: Value for the key or the default.
        """

    def get(self, key: KMap, default: object = _MISSING) -> object:
        """Return the value for a key, falling back to the default.

        Args:
            key (KMap): Key to look up.
            default (object): Fallback value when missing.

        Returns:
            object: Value for the key or the default.
        """
        if default is _MISSING:
            return self._data.get(key)
        return self._data.get(key, default)

    def set(self, key: KMap, value: V) -> '_MapBackend[KMap, V]':
        """Return a new backend with the key set.

        Args:
            key (KMap): Key to set.
            value (V): Value to store.

        Returns:
            _MapBackend[KMap, V]: Updated backend instance.
        """
        return _new_map_backend(self._data.set(key, value))

    def delete(self, key: KMap) -> '_MapBackend[KMap, V]':
        """Return a new backend with the key removed.

        Args:
            key (KMap): Key to remove.

        Returns:
            _MapBackend[KMap, V]: Updated backend instance.

        Raises:
            TypeError: When the backend does not support deletion.
            KeyError: When the key is not present.
        """
        if self._delete is None:
            raise TypeError('MapBackend data does not support delete or remove')
        if key not in self._data:
            raise KeyError(key)
        return _new_map_backend(self._delete(key))

    def update(self, values: TypingMapping[KMap, V]) -> '_MapBackend[KMap, V]':
        """Return a new backend updated with provided values.

        Args:
            values (TypingMapping[KMap, V]): Values to merge.

        Returns:
            _MapBackend[KMap, V]: Updated backend instance.
        """
        if _is_map_backend(values):
            values = cast(MapBackend[KMap, V], values).to_dict()
        return _new_map_backend(self._data.update(values))

    def items(self) -> TypingItemsView[KMap, V]:
        """Return an iterable over key/value pairs.

        Returns:
            TypingItemsView[KMap, V]: Iterable of key/value pairs.
        """
        return cast(TypingItemsView[KMap, V], self._data.items())

    def __contains__(self, key: object) -> bool:
        return key in self._data

    def __getitem__(self, key: KMap) -> V:
        return cast(V, self._data[key])

    def __iter__(self) -> TypingIterator[KMap]:
        return iter(self._data)

    def __len__(self) -> int:
        return len(self._data)

    def to_dict(self) -> dict:
        """Return a shallow dict copy of the backend data.

        Returns:
            dict: Shallow copy of the backend data.
        """
        return dict(self._data)


@functools.lru_cache(maxsize=3)
def _select_backend(
    mode: str,
) -> Tuple[Callable[[Optional[TypingMapping[KMap, V]]], MapBackend[KMap, V]], dict]:
    """Select backend.

    Args:
        mode (str): Input mode.

    Returns:
        Tuple[Callable[[Optional[TypingMapping[KMap, V]]], MapBackend[KMap, V]], dict]: Computed result.

    Raises:
        ValueError: Raised when the operation fails.
        _IMMUTABLES_EXCEPTIONS: Raised when the operation fails.
    """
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

    info = _build_backend_info(
        mode=mode,
        selected='pyrsistent',
        version=getattr(_PYRSISTENT, '__version__', None),
    )
    return _pyrsistent_factory, info


def _load_immutables() -> Any:
    """Import immutables or raise an explicit ImportError.

    Returns:
        Any: Imported immutables module.

    Raises:
        ImportError: If immutables is not installed.
    """
    try:
        return cast(Any, __import__('immutables', fromlist=['Map']))
    except ImportError as exc:
        raise ImportError('immutables is required for immutables map mode') from exc


def _is_map_backend(value: object) -> bool:
    """Return True when value already matches the MapBackend protocol.

    Args:
        value (object): Input value.

    Returns:
        bool: Computed result.
    """
    if not isinstance(value, MappingABC):
        return False
    required = ('set', 'delete', 'update', 'to_dict')
    return all(hasattr(value, attr) for attr in required)


# ============================================================================
# Module State
# ============================================================================

_PYRSISTENT = _load_pyrsistent()
