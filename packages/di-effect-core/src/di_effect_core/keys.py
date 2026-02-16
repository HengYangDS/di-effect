"""Dependency key types for explicit registry addressing (ADR-030)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Type
from typing import Union

from di_effect_compat import attrs
from di_effect_core.normalize import normalize_dotted_name
from di_effect_core.normalize import normalize_path as _normalize_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Path',
    'TypeKey',
    'NameKey',
    'DepKey',
    'ensure_dep_key',
    'normalize_dep_key',
    'normalize_path',
    'name_key_from_path',
    'key_kind',
    'key_canonical',
    'key_display',
    'key_id',
    'key_metadata',
]

# ============================================================================
# Public API
# ============================================================================

Path = Tuple[str, ...]
DepKey = Union['TypeKey', 'NameKey']


@attrs.frozen
class TypeKey:
    """Explicit type-based dependency key."""

    dep_type: Type[Any] = attrs.field()

    @property
    def canonical(self) -> str:
        return f'{self.dep_type.__module__}.{self.dep_type.__qualname__}'

    @property
    def module(self) -> str:
        return self.dep_type.__module__

    @property
    def qualname(self) -> str:
        return self.dep_type.__qualname__

    @property
    def display(self) -> str:
        return self.dep_type.__qualname__

    def __str__(self) -> str:
        return self.canonical


@attrs.frozen
class NameKey:
    """Explicit name-based dependency key."""

    canonical: str = attrs.field()
    display: Optional[str] = attrs.field(default=None)

    def __attrs_post_init__(self) -> None:
        canonical = _normalize_name(self.canonical)
        object.__setattr__(self, 'canonical', canonical)
        if self.display is None:
            object.__setattr__(self, 'display', canonical)

    @property
    def name(self) -> str:
        return self.canonical

    def __str__(self) -> str:
        return self.canonical


def normalize_path(path: Sequence[str]) -> str:
    return _normalize_path(path, field='Path')


def ensure_dep_key(value: DepKey) -> DepKey:
    if isinstance(value, (TypeKey, NameKey)):
        return value
    raise TypeError('DepKey must be TypeKey or NameKey')


def normalize_dep_key(value: Any) -> DepKey:
    if isinstance(value, (TypeKey, NameKey)):
        return value
    if isinstance(value, type):
        return TypeKey(value)
    raise TypeError('DepKey must be TypeKey or NameKey')


def name_key_from_path(path: Sequence[str], display: Optional[str] = None) -> NameKey:
    canonical = normalize_path(path)
    return NameKey(canonical=canonical, display=display)


def key_kind(dep_key: DepKey) -> str:
    if isinstance(dep_key, TypeKey):
        return 'type'
    if isinstance(dep_key, NameKey):
        return 'name'
    raise TypeError('DepKey must be TypeKey or NameKey')


def key_canonical(dep_key: DepKey) -> str:
    if isinstance(dep_key, TypeKey):
        return dep_key.canonical
    if isinstance(dep_key, NameKey):
        return dep_key.canonical
    raise TypeError('DepKey must be TypeKey or NameKey')


def key_display(dep_key: DepKey) -> str:
    if isinstance(dep_key, TypeKey):
        return dep_key.display
    if isinstance(dep_key, NameKey):
        return dep_key.display or dep_key.canonical
    raise TypeError('DepKey must be TypeKey or NameKey')


def key_id(dep_key: DepKey) -> str:
    return f'{key_kind(dep_key)}:{key_canonical(dep_key)}'


def key_metadata(dep_key: DepKey) -> dict:
    if isinstance(dep_key, TypeKey):
        return {
            'kind': 'type',
            'canonical': dep_key.canonical,
            'display': dep_key.display,
            'module': dep_key.module,
            'qualname': dep_key.qualname,
        }
    if isinstance(dep_key, NameKey):
        return {
            'kind': 'name',
            'canonical': dep_key.canonical,
            'display': dep_key.display or dep_key.canonical,
        }
    raise TypeError('DepKey must be TypeKey or NameKey')


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_name(value: str) -> str:
    return normalize_dotted_name(value, field='NameKey canonical')
