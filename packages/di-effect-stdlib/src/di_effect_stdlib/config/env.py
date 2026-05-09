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
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional

from di_effect_stdlib.casting.core import cast
from di_effect_stdlib.config._env_support import _cast_list_items
from di_effect_stdlib.config._env_support import _get_env_collection
from di_effect_stdlib.config._env_support import _get_env_scalar
from di_effect_stdlib.config._env_support import _get_env_value_typed
from di_effect_stdlib.constants.strings import DEFAULT_DELIMITER

# ============================================================================
# Public API
# ============================================================================


class EnvReader:
    """Read environment values from a mapping."""

    def __init__(
        self,
        environ: Optional[Mapping[str, str]] = None,
        *,
        case_insensitive: bool = True,
    ) -> None:
        """Initialize an environment reader."""
        self._environ = environ
        self._case_insensitive = case_insensitive

    def _get_scalar(self, key: str, default: object, value_type: type) -> object:
        """Read one scalar environment value from the reader mapping."""
        return _get_env_scalar(
            key,
            default=default,
            value_type=value_type,
            case_insensitive=self._case_insensitive,
            environ=self._environ,
        )

    def get(
        self,
        key: str,
        default: object = None,
        caster: Optional[Callable[[str], object]] = None,
        delimiter: str = DEFAULT_DELIMITER,
        case_insensitive: Optional[bool] = None,
    ) -> object:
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
        return typing.cast(bool, self._get_scalar(key, default, bool))

    def get_int(self, key: str, default: int = 0) -> int:
        """Get an integer environment value from the reader mapping."""
        return typing.cast(int, self._get_scalar(key, default, int))

    def get_float(self, key: str, default: float = 0.0) -> float:
        """Get a float environment value from the reader mapping."""
        return typing.cast(float, self._get_scalar(key, default, float))

    def get_list(
        self,
        key: str,
        default: Optional[List[object]] = None,
        element_type: Optional[type] = None,
        delimiter: str = DEFAULT_DELIMITER,
    ) -> List[object]:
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
        default: Optional[Dict[str, object]] = None,
    ) -> Dict[str, object]:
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
        caster: Optional[Callable[[str], object]] = None,
        delimiter: str = DEFAULT_DELIMITER,
    ) -> object:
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
    default: object = None,
    caster: Optional[Callable[[str], object]] = None,
    delimiter: str = DEFAULT_DELIMITER,
    case_insensitive: bool = True,
    environ: Optional[Mapping[str, str]] = None,
) -> object:
    """Get an environment variable with optional type casting."""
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
    """Get a boolean environment variable."""
    return typing.cast(
        bool,
        _get_env_scalar(
            key,
            default=default,
            value_type=bool,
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
    """Get an integer environment variable."""
    return typing.cast(
        int,
        _get_env_scalar(
            key,
            default=default,
            value_type=int,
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
    """Get a float environment variable."""
    return typing.cast(
        float,
        _get_env_scalar(
            key,
            default=default,
            value_type=float,
            case_insensitive=case_insensitive,
            environ=environ,
        ),
    )


def get_env_list(
    key: str,
    default: Optional[List[object]] = None,
    element_type: Optional[type] = None,
    delimiter: str = DEFAULT_DELIMITER,
    case_insensitive: bool = True,
    environ: Optional[Mapping[str, str]] = None,
) -> List[object]:
    """Get a list environment variable."""
    items: List[object] = typing.cast(
        List[object],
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
    default: Optional[Dict[str, object]] = None,
    case_insensitive: bool = True,
    environ: Optional[Mapping[str, str]] = None,
) -> Dict[str, object]:
    """Get a dictionary environment variable (JSON format)."""
    return typing.cast(
        Dict[str, object],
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
    caster: Optional[Callable[[str], object]] = None,
    delimiter: str = DEFAULT_DELIMITER,
    case_insensitive: bool = True,
    environ: Optional[Mapping[str, str]] = None,
) -> object:
    """Require an environment variable, raising when missing."""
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


def _resolve_case_insensitive(value: Optional[bool], fallback: bool) -> bool:
    return fallback if value is None else value
