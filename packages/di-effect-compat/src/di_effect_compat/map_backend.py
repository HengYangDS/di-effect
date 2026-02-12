"""Backend abstractions for immutable maps."""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Iterable
from typing import Iterator
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import TypeVar

import pyrsistent
from pyrsistent import pmap

import di_effect_compat.attrs as attrs

try:
    from pyrsistent.typing import PMap
except ImportError:
    PMap = Mapping  # type: ignore[misc,assignment]

__all__ = [
    'MapBackend',
    'map_backend',
    'map_backend_info',
]

K = TypeVar('K')
V = TypeVar('V')


@attrs.frozen
class MapBackend:
    """Persistent map wrapper with a small, stable API."""

    _data: Mapping[K, V] = attrs.field(factory=pmap)

    def get(self, key: K, default: Optional[V] = None) -> Optional[V]:
        return self._data.get(key, default)

    def set(self, key: K, value: V) -> 'MapBackend':
        return MapBackend(self._data.set(key, value))

    def delete(self, key: K) -> 'MapBackend':
        if hasattr(self._data, 'delete'):
            return MapBackend(self._data.delete(key))
        if hasattr(self._data, 'remove'):
            return MapBackend(self._data.remove(key))
        return MapBackend(self._data.discard(key))

    def update(self, values: Mapping[K, V]) -> 'MapBackend':
        return MapBackend(self._data.update(values))

    def items(self) -> Iterable[Tuple[K, V]]:
        return self._data.items()

    def __contains__(self, key: K) -> bool:
        return key in self._data

    def __getitem__(self, key: K) -> V:
        return self._data[key]

    def __iter__(self) -> Iterator[K]:
        return iter(self._data)

    def __len__(self) -> int:
        return len(self._data)

    def to_dict(self) -> dict:
        return dict(self._data)


def map_backend(values: Optional[Mapping[K, V]] = None, mode: str = 'auto') -> MapBackend:
    """Create a MapBackend from optional values."""
    global _BACKEND_FACTORY, _BACKEND_INFO

    if mode == 'auto':
        if _BACKEND_FACTORY is None:
            _BACKEND_FACTORY, _BACKEND_INFO = _select_backend('auto')
        return _BACKEND_FACTORY(values)

    factory, _ = _select_backend(mode)
    return factory(values)


def map_backend_info() -> dict:
    global _BACKEND_FACTORY, _BACKEND_INFO

    if _BACKEND_INFO is None or _BACKEND_FACTORY is None:
        _BACKEND_FACTORY, _BACKEND_INFO = _select_backend('auto')
    return dict(_BACKEND_INFO or {})


def _select_backend(
    mode: str,
) -> Tuple[Callable[[Optional[Mapping[K, V]]], MapBackend], dict]:
    if mode not in ('auto', 'immutables', 'pyrsistent'):
        raise ValueError('mode must be auto, immutables, or pyrsistent')

    if mode in ('auto', 'immutables'):
        try:
            import immutables

            def factory(values: Optional[Mapping[K, V]] = None) -> MapBackend:
                return MapBackend(immutables.Map(values or {}))

            info = {
                'mode': mode,
                'selected': 'immutables',
                'version': getattr(immutables, '__version__', None),
            }
            return factory, info
        except (ImportError, OSError):
            if mode == 'immutables':
                raise

    def factory(values: Optional[Mapping[K, V]] = None) -> MapBackend:
        return MapBackend(pmap(values or {}))

    info = {
        'mode': mode,
        'selected': 'pyrsistent',
        'version': getattr(pyrsistent, '__version__', None),
    }
    return factory, info


_BACKEND_FACTORY: Optional[Callable[[Optional[Mapping[K, V]]], MapBackend]] = None
_BACKEND_INFO: Optional[dict] = None
