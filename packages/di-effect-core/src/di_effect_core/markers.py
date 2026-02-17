"""Dependency annotation markers and parsing helpers."""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache
from typing import Any
from typing import Generic
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_core.keys import NameKey
from di_effect_core.lazy import lazy_target
from di_effect_core.types import T

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'Inject',
    'Param',
    'Value',
    'ConfigKey',
    'ParamSpec',
    'parse_param_annotation',
]

# ============================================================================
# Types and Constants
# ============================================================================

KIND_INJECT = 'inject'
KIND_PARAM = 'param'
KIND_VALUE = 'value'
KIND_CONFIG = 'config'
KIND_UNMARKED = 'unmarked'
KIND_MISSING = 'missing'

# ============================================================================
# Public API
# ============================================================================


class Inject(Generic[T]):
    """Explicit DI dependency marker."""


class Param(Generic[T]):
    """Explicit runtime parameter marker (not injected)."""


class Value(Generic[T]):
    """Explicit value dependency marker (NameKey from parameter name)."""


class ConfigKey(Generic[T]):
    """Explicit config dependency marker (NameKey with config prefix)."""


@frozen
class ParamSpec:
    """Parsed parameter annotation detail."""

    name: str
    kind: str
    annotation: Any
    target: Optional[Any] = None
    lazy: bool = False


def parse_param_annotation(name: str, annotation: Any) -> ParamSpec:
    """Parse a dependency annotation into a normalized spec."""
    try:
        return _parse_param_annotation_cached(name, annotation)
    except TypeError:
        return _parse_param_annotation(name, annotation)


# ============================================================================
# Private Helpers
# ============================================================================


@lru_cache(maxsize=1024)
def _parse_param_annotation_cached(name: str, annotation: Any) -> ParamSpec:
    return _parse_param_annotation(name, annotation)


def _parse_param_annotation(name: str, annotation: Any) -> ParamSpec:
    if annotation is None:
        return ParamSpec(name=name, kind=KIND_MISSING, annotation=None)

    lazy, inner = _unwrap_lazy(annotation)
    marker = _marker_origin(inner)
    if marker is None:
        return ParamSpec(name=name, kind=KIND_UNMARKED, annotation=annotation, lazy=lazy)

    arg = _marker_arg(inner)
    if marker is Param:
        return ParamSpec(name=name, kind=KIND_PARAM, annotation=annotation, target=arg, lazy=lazy)

    if marker is Inject:
        lazy_inner, arg_inner = _unwrap_lazy(arg)
        return ParamSpec(
            name=name,
            kind=KIND_INJECT,
            annotation=annotation,
            target=arg_inner,
            lazy=lazy or lazy_inner,
        )

    if marker is Value:
        return ParamSpec(
            name=name,
            kind=KIND_VALUE,
            annotation=annotation,
            target=_value_key(name),
            lazy=lazy,
        )

    if marker is ConfigKey:
        return ParamSpec(
            name=name,
            kind=KIND_CONFIG,
            annotation=annotation,
            target=_config_key(name),
            lazy=lazy,
        )

    return ParamSpec(name=name, kind=KIND_UNMARKED, annotation=annotation, lazy=lazy)


def _get_origin(value: Any) -> Optional[Any]:
    return getattr(value, '__origin__', None)


def _get_args(value: Any) -> Tuple[Any, ...]:
    return getattr(value, '__args__', ()) or ()


def _marker_origin(value: Any) -> Optional[Any]:
    origin = _get_origin(value)
    if origin in (Inject, Param, Value, ConfigKey):
        return origin
    if value in (Inject, Param, Value, ConfigKey):
        return value
    return None


def _marker_arg(value: Any) -> Optional[Any]:
    args = _get_args(value)
    if args:
        return args[0]
    return None


def _unwrap_lazy(annotation: Any) -> Tuple[bool, Any]:
    target = lazy_target(annotation)
    if target is None:
        return False, annotation
    return True, target


def _value_key(param_name: str) -> NameKey:
    return NameKey(param_name)


def _config_key(param_name: str) -> NameKey:
    return NameKey(f'config.{param_name}')
