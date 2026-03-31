"""Environment access helpers for configuration.

Responsibility: Provide safe environment parsing utilities so config stays robust.
Usage: Use when reading environment variables for config.
Boundary: No config file IO.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from contextlib import contextmanager
from typing import Any
from typing import Dict
from typing import Iterator
from typing import Mapping
from typing import Optional

from di_effect_core.constants import DEFAULT_MAX_RECURSION_DEPTH

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ENV_MISSING',
    'ENV_EMPTY',
    'expand_env_var',
    'get_env_raw',
    'read_env_value',
    'resolve_env_key',
    'with_env',
]

# ============================================================================
# Types and Constants
# ============================================================================

ENV_MISSING = object()
ENV_EMPTY = object()

# ============================================================================
# Public API
# ============================================================================


def expand_env_var(env_var: str, max_depth: int = DEFAULT_MAX_RECURSION_DEPTH) -> str:
    """Expand environment and home tokens in a string.

    Args:
        env_var (str): Raw value that may include environment references.
        max_depth (int): Maximum expansion depth to prevent cycles.

    Returns:
        str: Expanded string value.

    Raises:
        RuntimeError: If the expansion depth is exceeded.

    Examples:
        >>> expand_env_var('~/.config/${APP_NAME}')
    """
    if not env_var:
        return env_var

    if max_depth <= 0:
        if '$' in env_var or '~' in env_var or '%' in env_var:
            raise RuntimeError(f'Maximum environment expansion depth reached for: {env_var!r}')
        return env_var

    new_var = os.path.expanduser(os.path.expandvars(env_var))
    if new_var == env_var:
        return new_var

    return expand_env_var(new_var, max_depth - 1)


def resolve_env_key(
    key: str,
    *,
    case_insensitive: bool = True,
    environ: Optional[Mapping[str, str]] = None,
) -> Optional[str]:
    """Resolve an environment variable key with optional case folding.

    Args:
        key (str): Environment variable name to resolve.
        case_insensitive (bool): Whether to match keys case-insensitively.
        environ (Optional[Mapping[str, str]]): Optional environment mapping to search.

    Returns:
        Optional[str]: Resolved key if present, otherwise None.

    Examples:
        >>> resolve_env_key('Path', case_insensitive=True)  # doctest: +SKIP
    """
    env = environ or os.environ
    if key in env:
        return key
    if not case_insensitive:
        return None
    if environ is None or environ is os.environ:
        return _resolve_env_key_cached(key, env)
    needle = key.lower()
    for candidate in env:
        if candidate.lower() == needle:
            return candidate
    return None


def get_env_raw(
    key: str,
    *,
    case_insensitive: bool = True,
    environ: Optional[Mapping[str, str]] = None,
) -> Optional[str]:
    """Return raw environment variable value.

    Args:
        key (str): Environment variable name to read.
        case_insensitive (bool): Whether to match keys case-insensitively.
        environ (Optional[Mapping[str, str]]): Optional environment mapping to read from.

    Returns:
        Optional[str]: Raw value or None when missing.

    Examples:
        >>> get_env_raw('HOME')  # doctest: +SKIP
    """
    env = environ or os.environ
    resolved = resolve_env_key(
        key,
        case_insensitive=case_insensitive,
        environ=env,
    )
    if resolved is None:
        return None
    return env.get(resolved)


def read_env_value(
    key: str,
    *,
    case_insensitive: bool = True,
    environ: Optional[Mapping[str, str]] = None,
) -> Any:
    """Read an environment variable with missing/empty sentinels.

    Args:
        key (str): Environment variable name to read.
        case_insensitive (bool): Whether to match keys case-insensitively.
        environ (Optional[Mapping[str, str]]): Optional environment mapping to read from.

    Returns:
        Any: ENV_MISSING for missing, ENV_EMPTY for empty, or the raw value.

    Examples:
        >>> read_env_value('OPTIONAL_KEY')  # doctest: +SKIP
    """
    value = get_env_raw(
        key,
        case_insensitive=case_insensitive,
        environ=environ,
    )
    if value is None:
        return ENV_MISSING
    if value == '':
        return ENV_EMPTY
    return value


@contextmanager
def with_env(**overrides: str) -> Iterator[None]:
    """Temporarily override environment variables.

    Args:
        **overrides (str): Environment key/value overrides to apply.

    Yields:
        None: None.

    Examples:
        >>> with with_env(APP_MODE='test'):
        ...     pass
    """
    original = os.environ.copy()
    try:
        os.environ.update(overrides)
        yield
    finally:
        os.environ.clear()
        os.environ.update(original)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_env_key_cached(key: str, env: Mapping[str, str]) -> Optional[str]:
    """Resolve an env key using a cached case-folded map.

    Args:
        key (str): Lookup key.
        env (Mapping[str, str]): Input env.

    Returns:
        Optional[str]: Computed result.
    """
    needle = key.lower()
    cache: Dict[str, str] = _ENV_KEY_CACHE
    env_size = len(env)
    if env_size != _ENV_KEY_CACHE_SIZE:
        cache = {candidate.lower(): candidate for candidate in env}
        _set_env_key_cache(cache, env_size)
    resolved = cache.get(needle)
    if resolved is not None:
        if resolved in env:
            return resolved
        cache.pop(needle, None)
    for candidate in env:
        if candidate.lower() == needle:
            cache[needle] = candidate
            return candidate
    return None


def _set_env_key_cache(cache: Dict[str, str], size: int) -> None:
    """Update the cached environment key map.

    Args:
        cache (Dict[str, str]): Cached key mapping.
        size (int): Cache size hint.

    Notes:
        Updates module-level cache state for case-insensitive lookups.
    """
    global _ENV_KEY_CACHE, _ENV_KEY_CACHE_SIZE  # noqa: PLW0603

    _ENV_KEY_CACHE = cache
    _ENV_KEY_CACHE_SIZE = size


# ============================================================================
# Module State
# ============================================================================

_ENV_KEY_CACHE = {}  # type: Dict[str, str]
_ENV_KEY_CACHE_SIZE = -1
