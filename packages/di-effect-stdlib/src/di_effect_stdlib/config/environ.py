"""Raw access to the process environment for configuration.

Responsibility: Read, resolve, expand and temporarily override environment variables.
Usage: Use when reading raw environment values; `config.env` casts what this module reads.
Boundary: No casting and no config file IO.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from collections.abc import Generator
from collections.abc import Mapping
from contextlib import contextmanager
from pathlib import Path

from di_effect_core.constants import DEFAULT_MAX_RECURSION_DEPTH

# ============================================================================
# Types and Constants
# ============================================================================

ENV_MISSING = object()
ENV_EMPTY = object()

# ============================================================================
# Public API
# ============================================================================


def expand_env_var(env_var: str, max_depth: int = DEFAULT_MAX_RECURSION_DEPTH) -> str:
    """Expand environment and home tokens in a string."""
    if not env_var:
        return env_var

    if max_depth <= 0:
        if "$" in env_var or "~" in env_var:
            raise RuntimeError(f"Maximum environment expansion depth reached for: {env_var!r}")
        return env_var

    new_var = str(Path(os.path.expandvars(env_var)).expanduser())
    if new_var == env_var:
        return new_var

    return expand_env_var(new_var, max_depth - 1)


def resolve_env_key(
    key: str,
    *,
    case_insensitive: bool = True,
    environ: Mapping[str, str] | None = None,
) -> str | None:
    """Resolve an environment variable key with optional case folding."""
    env = os.environ if environ is None else environ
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
    environ: Mapping[str, str] | None = None,
) -> str | None:
    """Return raw environment variable value."""
    env = os.environ if environ is None else environ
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
    environ: Mapping[str, str] | None = None,
) -> object:
    """Read an environment variable with missing/empty sentinels."""
    value = get_env_raw(
        key,
        case_insensitive=case_insensitive,
        environ=environ,
    )
    if value is None:
        return ENV_MISSING
    if value == "":
        return ENV_EMPTY
    return value


@contextmanager
def with_env(**overrides: str) -> Generator[None]:
    """Temporarily override environment variables."""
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


def _resolve_env_key_cached(key: str, env: Mapping[str, str]) -> str | None:
    """Resolve an env key using a cached case-folded map."""
    needle = key.lower()
    cache: dict[str, str] = _ENV_KEY_CACHE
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


def _set_env_key_cache(cache: dict[str, str], size: int) -> None:
    """Update the cached environment key map.

    Notes:
        Updates module-level cache state for case-insensitive lookups.
    """
    global _ENV_KEY_CACHE, _ENV_KEY_CACHE_SIZE  # noqa: PLW0603

    _ENV_KEY_CACHE = cache
    _ENV_KEY_CACHE_SIZE = size


# ============================================================================
# Module State
# ============================================================================

_ENV_KEY_CACHE: dict[str, str] = {}
_ENV_KEY_CACHE_SIZE = -1
