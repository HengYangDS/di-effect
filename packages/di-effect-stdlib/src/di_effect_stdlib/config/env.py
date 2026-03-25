"""Environment configuration access helpers.

Responsibility: Provide typed accessors for environment variables so call sites stay consistent.
Usage: Use to read env vars in config flows.
Boundary: No config file IO.
"""

# ============================================================================
# Imports
# ============================================================================

import platform
import typing
from typing import Any
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional

import di_effect_core.config.env as env_module
from di_effect_core.exceptions.config import ConfigError as _ConfigError
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from di_effect_core.result.safe import attempt
from di_effect_stdlib.casting.core import cast
from di_effect_stdlib.casting.core import cast_result
from di_effect_stdlib.constants.strings import DEFAULT_DELIMITER

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'EnvReader',
    'get_env',
    'get_env_bool',
    'get_env_dict',
    'get_env_float',
    'get_env_int',
    'get_env_list',
    'require_env',
]

# ============================================================================
# Types and Constants
# ============================================================================

_ENV_CAST_EXCEPTIONS = (TypeError, ValueError)

# ============================================================================
# Public API
# ============================================================================


class EnvReader:
    """Read environment values from a mapping.

    Args:
        environ: Optional environment mapping (defaults to os.environ).
        case_insensitive: Whether to match keys case-insensitively.
    """

    def __init__(
        self,
        environ: Optional[Mapping[str, str]] = None,
        *,
        case_insensitive: bool = True,
    ) -> None:
        """Initialize an environment reader.

        Args:
            environ: Optional environment mapping.
            case_insensitive: Whether to match keys case-insensitively.
        """
        self._environ = environ
        self._case_insensitive = case_insensitive

    def get(
        self,
        key: str,
        default: Any = None,
        caster: Optional[Callable[[str], Any]] = None,
        delimiter: str = DEFAULT_DELIMITER,
        case_insensitive: Optional[bool] = None,
    ) -> Any:
        """Get an environment value from the reader mapping."""
        return get_env(
            key,
            default=default,
            caster=caster,
            delimiter=delimiter,
            case_insensitive=_resolve_case_insensitive(case_insensitive, self._case_insensitive),
            environ=self._environ,
        )

    def get_bool(self, key: str, default: bool = False) -> bool:
        """Get a boolean environment value from the reader mapping."""
        return typing.cast(
            bool,
            get_env(
                key,
                default=default,
                caster=lambda v: cast(v, bool),
                case_insensitive=self._case_insensitive,
                environ=self._environ,
            ),
        )

    def get_int(self, key: str, default: int = 0) -> int:
        """Get an integer environment value from the reader mapping."""
        return typing.cast(
            int,
            get_env(
                key,
                default=default,
                caster=lambda v: cast(v, int),
                case_insensitive=self._case_insensitive,
                environ=self._environ,
            ),
        )

    def get_float(self, key: str, default: float = 0.0) -> float:
        """Get a float environment value from the reader mapping."""
        return typing.cast(
            float,
            get_env(
                key,
                default=default,
                caster=lambda v: cast(v, float),
                case_insensitive=self._case_insensitive,
                environ=self._environ,
            ),
        )

    def get_list(
        self,
        key: str,
        default: Optional[List[Any]] = None,
        element_type: Optional[type] = None,
        delimiter: str = DEFAULT_DELIMITER,
    ) -> List[Any]:
        """Get a list environment value from the reader mapping."""
        return get_env_list(
            key,
            default=default,
            element_type=element_type,
            delimiter=delimiter,
            case_insensitive=self._case_insensitive,
            environ=self._environ,
        )

    def get_dict(
        self,
        key: str,
        default: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Get a dict environment value from the reader mapping."""
        return get_env_dict(
            key,
            default=default,
            case_insensitive=self._case_insensitive,
            environ=self._environ,
        )

    def require(
        self,
        key: str,
        caster: Optional[Callable[[str], Any]] = None,
        delimiter: str = DEFAULT_DELIMITER,
    ) -> Any:
        """Require an environment value from the reader mapping."""
        return require_env(
            key,
            caster=caster,
            delimiter=delimiter,
            case_insensitive=self._case_insensitive,
            environ=self._environ,
        )


def get_env(
    key: str,
    default: Any = None,
    caster: Optional[Callable[[str], Any]] = None,
    delimiter: str = DEFAULT_DELIMITER,
    case_insensitive: bool = True,
    environ: Optional[Mapping[str, str]] = None,
) -> Any:
    """Get an environment variable with optional type casting.

    Args:
        key: Environment variable name.
        default: Default value when missing.
        caster: Optional function to cast the raw value.
        delimiter: Delimiter used for collection casting.
        case_insensitive: Whether to match keys case-insensitively.
        environ: Optional environment mapping override.

    Returns:
        Parsed value or default.
    """
    return _get_env_value_typed(
        key,
        default=default,
        caster=caster,
        delimiter=delimiter,
        case_insensitive=case_insensitive,
        environ=environ,
    )


def get_env_bool(
    key: str,
    default: bool = False,
    *,
    case_insensitive: bool = True,
    environ: Optional[Mapping[str, str]] = None,
) -> bool:
    """Get a boolean environment variable.

    Args:
        key: Environment variable name.
        default: Default boolean value.
        case_insensitive: Whether to match keys case-insensitively.
        environ: Optional environment mapping override.

    Returns:
        Parsed boolean value.
    """
    return typing.cast(
        bool,
        get_env(
            key,
            default=default,
            caster=lambda v: cast(v, bool),
            case_insensitive=case_insensitive,
            environ=environ,
        ),
    )


def get_env_int(
    key: str,
    default: int = 0,
    *,
    case_insensitive: bool = True,
    environ: Optional[Mapping[str, str]] = None,
) -> int:
    """Get an integer environment variable.

    Args:
        key: Environment variable name.
        default: Default integer value.
        case_insensitive: Whether to match keys case-insensitively.
        environ: Optional environment mapping override.

    Returns:
        Parsed integer value.
    """
    return typing.cast(
        int,
        get_env(
            key,
            default=default,
            caster=lambda v: cast(v, int),
            case_insensitive=case_insensitive,
            environ=environ,
        ),
    )


def get_env_float(
    key: str,
    default: float = 0.0,
    *,
    case_insensitive: bool = True,
    environ: Optional[Mapping[str, str]] = None,
) -> float:
    """Get a float environment variable.

    Args:
        key: Environment variable name.
        default: Default float value.
        case_insensitive: Whether to match keys case-insensitively.
        environ: Optional environment mapping override.

    Returns:
        Parsed float value.
    """
    return typing.cast(
        float,
        get_env(
            key,
            default=default,
            caster=lambda v: cast(v, float),
            case_insensitive=case_insensitive,
            environ=environ,
        ),
    )


def get_env_list(
    key: str,
    default: Optional[List[Any]] = None,
    element_type: Optional[type] = None,
    delimiter: str = DEFAULT_DELIMITER,
    case_insensitive: bool = True,
    environ: Optional[Mapping[str, str]] = None,
) -> List[Any]:
    """Get a list environment variable.

    Args:
        key: Environment variable name.
        default: Default list value when missing.
        element_type: Optional element type to cast each item.
        delimiter: Delimiter used for list parsing.
        case_insensitive: Whether to match keys case-insensitively.
        environ: Optional environment mapping override.

    Returns:
        List value parsed from the environment.
    """
    items: List[Any] = typing.cast(
        List[Any],
        _get_env_collection(
            key,
            default=default,
            factory=list,
            caster=lambda value: cast(value, list, delim=delimiter),
            delimiter=delimiter,
            case_insensitive=case_insensitive,
            target_type='list',
            environ=environ,
        ),
    )
    if element_type:
        return _cast_list_items(key, items, element_type)
    return items


def get_env_dict(
    key: str,
    default: Optional[Dict[str, Any]] = None,
    case_insensitive: bool = True,
    environ: Optional[Mapping[str, str]] = None,
) -> Dict[str, Any]:
    """Get a dictionary environment variable (JSON format).

    Args:
        key: Environment variable name.
        default: Default mapping when missing.
        case_insensitive: Whether to match keys case-insensitively.
        environ: Optional environment mapping override.

    Returns:
        Dictionary parsed from the environment.
    """
    return typing.cast(
        Dict[str, Any],
        _get_env_collection(
            key,
            default=default,
            factory=dict,
            caster=lambda value: cast(value, dict),
            delimiter=DEFAULT_DELIMITER,
            case_insensitive=case_insensitive,
            target_type='dict',
            environ=environ,
        ),
    )


def require_env(
    key: str,
    caster: Optional[Callable[[str], Any]] = None,
    delimiter: str = DEFAULT_DELIMITER,
    case_insensitive: bool = True,
    environ: Optional[Mapping[str, str]] = None,
) -> Any:
    """Require an environment variable, raising when missing.

    Args:
        key: Environment variable name.
        caster: Optional function to cast the raw value.
        delimiter: Delimiter used for collection casting.
        case_insensitive: Whether to match keys case-insensitively.
        environ: Optional environment mapping override.

    Returns:
        Parsed value from the environment.

    Raises:
        RuntimeError: If the variable is missing or empty.
    """
    val = get_env(
        key,
        caster=caster,
        delimiter=delimiter,
        case_insensitive=case_insensitive,
        environ=environ,
    )
    if val is None or val == '':
        hint = 'export' if platform.system() != 'Windows' else 'set'
        raise RuntimeError(
            f'Missing required environment variable: {key}. Set with: {hint} {key}=<value>'
        )
    return val


# ============================================================================
# Private Helpers
# ============================================================================


def _describe_type(value: Any) -> str:
    """Describe type."""
    return getattr(value, '__name__', repr(value))


def _resolve_env_target_type(target_type: Optional[str], default: Any) -> str:
    """Resolve env target type."""
    if target_type:
        return target_type
    if default is None:
        return 'str'
    return _describe_type(type(default))


def _raise_env_cast_error(
    *,
    key: str,
    value: Any,
    target_type: str,
    exc: Exception,
    item: bool = False,
) -> None:
    """Return raise env cast error."""
    if item:
        message = f'Failed to cast environment variable {key} list item to type {target_type}'
    else:
        message = f'Failed to cast environment variable {key}={value!r} to type {target_type}'
    error = _ConfigError(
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
    default: Any,
    caster: Optional[Callable[[str], Any]],
    delimiter: str,
    target_type: Optional[str] = None,
) -> Any:
    """Cast env value."""
    if caster is not None:
        result = attempt(caster, raw)
    elif default is not None:
        result = cast_result(raw, type(default), delimiter=delimiter)
    else:
        return raw

    if isinstance(result, Failure):
        resolved_target = _resolve_env_target_type(target_type, default)
        _raise_env_cast_error(
            key=key,
            value=raw,
            target_type=resolved_target,
            exc=result.error,
        )

    success = typing.cast(Success[Exception, Any], result)
    return success.value


def _get_env_value(
    key: str,
    *,
    default: Any,
    empty_default: Any,
    caster: Optional[Callable[[str], Any]],
    delimiter: str,
    case_insensitive: bool,
    environ: Optional[Mapping[str, str]],
    target_type: Optional[str] = None,
) -> Any:
    """Read an env value and apply defaults/casting."""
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
        raw,
        default=default,
        caster=caster,
        delimiter=delimiter,
        target_type=target_type,
    )


def _get_env_value_typed(
    key: str,
    *,
    default: Any,
    empty_default: Any = None,
    caster: Optional[Callable[[str], Any]] = None,
    delimiter: str = DEFAULT_DELIMITER,
    case_insensitive: bool = True,
    environ: Optional[Mapping[str, str]] = None,
    target_type: Optional[str] = None,
) -> Any:
    """Read an env value with typed defaults."""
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


def _cast_list_items(key: str, items: List[Any], element_type: type) -> List[Any]:
    """Cast list items."""
    casted = []
    for item in items:
        try:
            casted.append(cast(item, element_type))
        except _ENV_CAST_EXCEPTIONS as exc:
            type_name = _describe_type(element_type)
            _raise_env_cast_error(
                key=key,
                value=item,
                target_type=type_name,
                exc=typing.cast(Exception, exc),
                item=True,
            )
    return casted


def _resolve_collection_default(default: Optional[Any], factory: Callable[[], Any]) -> Any:
    """Resolve collection default."""
    if default is None:
        return factory()
    return default


def _get_env_collection(
    key: str,
    *,
    default: Optional[Any],
    factory: Callable[[], Any],
    caster: Callable[[str], Any],
    delimiter: str,
    case_insensitive: bool,
    target_type: str,
    environ: Optional[Mapping[str, str]],
) -> Any:
    """Read a collection value from env."""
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


def _resolve_case_insensitive(value: Optional[bool], fallback: bool) -> bool:
    return fallback if value is None else value
