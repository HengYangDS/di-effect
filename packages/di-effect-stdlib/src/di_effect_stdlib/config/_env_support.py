"""Internal helpers for stdlib environment accessors.

Responsibility: implement shared casting and collection parsing for env accessors.
Usage: imported by `di_effect_stdlib.config.env` only.
Boundary: internal env parsing only; no public config API.
"""

# ============================================================================
# Imports
# ============================================================================

import typing
from typing import Callable
from typing import List
from typing import Mapping
from typing import Optional

import di_effect_core.config.env as env_module
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.result.safe import attempt
from di_effect_stdlib.casting.core import cast
from di_effect_stdlib.casting.core import cast_result
from di_effect_stdlib.constants.strings import DEFAULT_DELIMITER

# ============================================================================
# Types and Constants
# ============================================================================

_ENV_CAST_EXCEPTIONS = (TypeError, ValueError)

# ============================================================================
# Private Helpers
# ============================================================================


def _describe_type(value: object) -> str:
    """Describe one type-like value."""
    return getattr(value, '__name__', repr(value))


def _resolve_env_target_type(target_type: Optional[str], default: object) -> str:
    """Resolve the fallback target type label for one env cast."""
    if target_type:
        return target_type
    if default is None:
        return 'str'
    return _describe_type(type(default))


def _raise_env_cast_error(
    *,
    key: str,
    value: object,
    target_type: str,
    exc: Exception,
    item: bool = False,
) -> None:
    """Raise one normalized environment cast error."""
    if item:
        message = f'Failed to cast environment variable {key} list item to type {target_type}'
    else:
        message = f'Failed to cast environment variable {key}={value!r} to type {target_type}'
    error = ConfigError(
        message,
        key=key,
        value=value,
        target_type=target_type,
    )
    raise error from exc


def _cast_env_value(
    key: str,
    raw: str,
    *,
    default: object,
    caster: Optional[Callable[[str], object]],
    delimiter: str,
    target_type: Optional[str] = None,
) -> object:
    """Cast one raw env value with optional target-type reporting."""
    if caster is not None:
        result = attempt(caster, raw)
    elif default is not None:
        result = cast_result(raw, type(default), delimiter=delimiter)
    else:
        return raw

    if isinstance(result, Failure):
        resolved_target = _resolve_env_target_type(target_type, default)
        failure = typing.cast('Failure[Exception, object]', result)
        _raise_env_cast_error(
            key=key,
            value=raw,
            target_type=resolved_target,
            exc=failure.error,
        )

    success = typing.cast('Success[Exception, object]', result)
    return success.value


def _get_env_value(
    key: str,
    *,
    default: object,
    empty_default: object,
    caster: Optional[Callable[[str], object]],
    delimiter: str,
    case_insensitive: bool,
    environ: Optional[Mapping[str, str]],
    target_type: Optional[str] = None,
) -> object:
    """Read one env value and apply default and casting rules."""
    raw = env_module.read_env_value(
        key,
        case_insensitive=case_insensitive,
        environ=environ,
    )
    if raw is env_module.ENV_MISSING:
        return default
    if raw is env_module.ENV_EMPTY:
        return empty_default
    return _cast_env_value(
        key,
        typing.cast(str, raw),
        default=default,
        caster=caster,
        delimiter=delimiter,
        target_type=target_type,
    )


def _get_env_value_typed(
    key: str,
    *,
    default: object,
    empty_default: object = None,
    caster: Optional[Callable[[str], object]] = None,
    delimiter: str = DEFAULT_DELIMITER,
    case_insensitive: bool = True,
    environ: Optional[Mapping[str, str]] = None,
    target_type: Optional[str] = None,
) -> object:
    """Read one env value with typed empty-default handling."""
    if empty_default is None:
        empty_default = '' if default is None else default
    return _get_env_value(
        key,
        default=default,
        empty_default=empty_default,
        caster=caster,
        delimiter=delimiter,
        case_insensitive=case_insensitive,
        environ=environ,
        target_type=target_type,
    )


def _cast_list_items(key: str, items: List[object], element_type: type) -> List[object]:
    """Cast one list payload item-by-item with normalized errors."""
    casted = []
    for item in items:
        try:
            casted.append(cast(item, element_type))
        except _ENV_CAST_EXCEPTIONS as exc:
            _raise_env_cast_error(
                key=key,
                value=item,
                target_type=_describe_type(element_type),
                exc=typing.cast(Exception, exc),
                item=True,
            )
    return casted


def _resolve_collection_default(default: Optional[object], factory: Callable[[], object]) -> object:
    """Resolve the effective default for one collection env value."""
    if default is None:
        return factory()
    return default


def _get_env_collection(
    key: str,
    *,
    default: Optional[object],
    factory: Callable[[], object],
    caster: Callable[[str], object],
    delimiter: str,
    case_insensitive: bool,
    target_type: str,
    environ: Optional[Mapping[str, str]],
) -> object:
    """Read one collection env value using canonical fallback behavior."""
    fallback = _resolve_collection_default(default, factory)
    return _get_env_value_typed(
        key,
        default=fallback,
        empty_default=fallback,
        caster=caster,
        delimiter=delimiter,
        case_insensitive=case_insensitive,
        target_type=target_type,
        environ=environ,
    )


def _get_env_scalar(
    key: str,
    *,
    default: object,
    value_type: type,
    case_insensitive: bool,
    environ: Optional[Mapping[str, str]],
) -> object:
    """Read and cast one scalar environment value."""
    return _get_env_value_typed(
        key,
        default=default,
        caster=lambda value: cast(value, value_type),
        case_insensitive=case_insensitive,
        environ=environ,
    )
