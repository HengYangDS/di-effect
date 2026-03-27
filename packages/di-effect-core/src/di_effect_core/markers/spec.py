"""Marker parsing helpers.

Responsibility: Parse dependency annotations into normalized specs so inputs stay canonical.
Usage: Use when inspecting call signatures.
Boundary: No resolution or injection.
"""

# ============================================================================
# Imports
# ============================================================================

from functools import lru_cache
from typing import Any
from typing import Optional
from typing import Tuple

import di_effect_core.markers.kinds as kinds  # noqa: PLR0402
from di_effect_compat.attrs import frozen
from di_effect_core.keys.core import NameKey
from di_effect_core.markers.injection import Inject
from di_effect_core.markers.injection import Param
from di_effect_core.markers.values import ConfigKey
from di_effect_core.markers.values import Value
from di_effect_core.runtime.lazy import lazy_target

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ParamSpec',
    'parse_param_annotation',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class ParamSpec:
    """Parsed parameter annotation detail.

    Attributes:
        name (str): Stored name.
        kind (str): Stored kind.
        annotation (Any): Stored annotation.
        target (Optional[Any]): Stored target.
        lazy (bool): Stored lazy.
    """

    name: str
    kind: str
    annotation: Any
    target: Optional[Any] = None
    lazy: bool = False


def parse_param_annotation(name: str, annotation: Any) -> ParamSpec:
    """Parse a dependency annotation into a normalized ParamSpec.

    Args:
        name (str): Parameter name.
        annotation (Any): Raw annotation value.

    Returns:
        ParamSpec: ParamSpec describing the dependency marker and target.

    Notes:
        Uses a cached parser when possible for performance.
    """
    try:
        return _parse_param_annotation_cached(name, annotation)
    except TypeError:
        return _parse_param_annotation(name, annotation)


# ============================================================================
# Private Helpers
# ============================================================================


@lru_cache(maxsize=1024)
def _parse_param_annotation_cached(name: str, annotation: Any) -> ParamSpec:
    """Return cached param annotation parse.

    Args:
        name (str): Item name.
        annotation (Any): Input annotation.

    Returns:
        ParamSpec: Computed result.
    """
    return _parse_param_annotation(name, annotation)


def _parse_param_annotation(name: str, annotation: Any) -> ParamSpec:
    """Parse param annotation.

    Args:
        name (str): Item name.
        annotation (Any): Input annotation.

    Returns:
        ParamSpec: Computed result.
    """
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


def _get_origin(value: Any) -> Optional[Any]:
    """Return origin.

    Args:
        value (Any): Input value.

    Returns:
        Optional[Any]: Computed result.
    """
    return getattr(value, '__origin__', None)


def _get_args(value: Any) -> Tuple[Any, ...]:
    """Return args.

    Args:
        value (Any): Input value.

    Returns:
        Tuple[Any, ...]: Computed result.
    """
    return getattr(value, '__args__', ()) or ()


def _marker_origin(value: Any) -> Optional[Any]:
    """Return marker origin.

    Args:
        value (Any): Input value.

    Returns:
        Optional[Any]: Computed result.
    """
    origin = _get_origin(value)
    if origin in (Inject, Param, Value, ConfigKey):
        return origin
    if value in (Inject, Param, Value, ConfigKey):
        return value
    return None


def _marker_arg(value: Any) -> Optional[Any]:
    """Return marker arg.

    Args:
        value (Any): Input value.

    Returns:
        Optional[Any]: Computed result.
    """
    args = _get_args(value)
    if args:
        return args[0]
    return None


def _unwrap_lazy(annotation: Any) -> Tuple[bool, Any]:
    """Return unwrap lazy.

    Args:
        annotation (Any): Input annotation.

    Returns:
        Tuple[bool, Any]: Computed result.
    """
    target = lazy_target(annotation)
    if target is None:
        return False, annotation
    return True, target


def _value_key(param_name: str) -> NameKey:
    """Build value key.

    Args:
        param_name (str): Input param name.

    Returns:
        NameKey: Computed result.
    """
    return NameKey(param_name)


def _config_key(param_name: str) -> NameKey:
    """Build config key.

    Args:
        param_name (str): Input param name.

    Returns:
        NameKey: Computed result.
    """
    return NameKey(f'config.{param_name}')
