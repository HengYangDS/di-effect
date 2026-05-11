"""Marker parsing helpers.

Responsibility: Parse dependency annotations into normalized specs so inputs stay canonical.
Usage: Use when inspecting call signatures.
Boundary: No resolution or injection.
"""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache
from typing import Optional
from typing import Tuple

import di_effect_core.markers.kinds as kinds
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.keys.core import NameKey
from di_effect_core.markers.injection import Inject
from di_effect_core.markers.injection import Param
from di_effect_core.markers.values import ConfigKey
from di_effect_core.markers.values import Value
from di_effect_core.runtime.lazy import lazy_target

# ============================================================================
# Public API
# ============================================================================


@frozen
class ParamSpec:
    """Parsed parameter annotation detail."""

    name: str
    kind: str
    annotation: object
    target: Optional[object] = None
    lazy: bool = False


def parse_param_annotation(name: str, annotation: object) -> ParamSpec:
    """Parse a dependency annotation into a normalized ParamSpec."""
    try:
        return _parse_param_annotation_cached(name, annotation)
    except TypeError:
        return _parse_param_annotation(name, annotation)


# ============================================================================
# Private Helpers
# ============================================================================


@lru_cache(maxsize=1024)
def _parse_param_annotation_cached(name: str, annotation: object) -> ParamSpec:
    """Return cached param annotation parse."""
    return _parse_param_annotation(name, annotation)


def _parse_param_annotation(name: str, annotation: object) -> ParamSpec:
    """Parse param annotation."""
    if annotation is None:
        return ParamSpec(name=name, kind=kinds.KIND_MISSING, annotation=None)

    lazy, inner = _unwrap_lazy(annotation)
    marker = _marker_origin(inner)
    if marker is None:
        return ParamSpec(
            name=name,
            kind=kinds.KIND_UNMARKED,
            annotation=annotation,
            lazy=lazy,
        )

    arg = _marker_arg(inner)
    if marker is Param:
        return ParamSpec(
            name=name,
            kind=kinds.KIND_PARAM,
            annotation=annotation,
            target=arg,
            lazy=lazy,
        )

    if marker is Inject:
        lazy_inner, arg_inner = _unwrap_lazy(arg)
        return ParamSpec(
            name=name,
            kind=kinds.KIND_INJECT,
            annotation=annotation,
            target=arg_inner,
            lazy=lazy or lazy_inner,
        )

    if marker is Value:
        return ParamSpec(
            name=name,
            kind=kinds.KIND_VALUE,
            annotation=annotation,
            target=_value_key(name),
            lazy=lazy,
        )

    if marker is ConfigKey:
        return ParamSpec(
            name=name,
            kind=kinds.KIND_CONFIG,
            annotation=annotation,
            target=_config_key(name),
            lazy=lazy,
        )

    return ParamSpec(name=name, kind=kinds.KIND_UNMARKED, annotation=annotation, lazy=lazy)


def _get_origin(value: object) -> Optional[object]:
    """Return origin."""
    return getattr(value, '__origin__', None)


def _get_args(value: object) -> Tuple[object, ...]:
    """Return args."""
    return getattr(value, '__args__', ()) or ()


def _marker_origin(value: object) -> Optional[object]:
    """Return marker origin."""
    origin = _get_origin(value)
    if origin in (Inject, Param, Value, ConfigKey):
        return origin
    if value in (Inject, Param, Value, ConfigKey):
        return value
    return None


def _marker_arg(value: object) -> Optional[object]:
    """Return marker arg."""
    args = _get_args(value)
    if args:
        return args[0]
    return None


def _unwrap_lazy(annotation: object) -> Tuple[bool, object]:
    """Return unwrap lazy."""
    target = lazy_target(annotation)
    if target is None:
        return False, annotation
    return True, target


def _value_key(param_name: str) -> NameKey:
    """Build value key."""
    return NameKey(param_name)


def _config_key(param_name: str) -> NameKey:
    """Build config key."""
    return NameKey(f'config.{param_name}')
