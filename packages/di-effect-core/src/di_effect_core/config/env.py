"""Environment access helpers for configuration.

Responsibility: Provide safe environment parsing utilities.
Usage: Use when reading environment variables for config.
Boundary: No config file IO.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from contextlib import contextmanager
from typing import Any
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
    """Recursively expand environment variables and tilde (~) in a string."""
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
    """Return the resolved environment key (case-insensitive if enabled)."""
    env = environ or os.environ
    if key in env:
        return key
    if not case_insensitive:
        return None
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
    """Return raw environment variable value (case-insensitive by default)."""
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
    """Read an environment variable and distinguish missing vs empty."""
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
    """Context manager to temporarily override environment variables."""
    original = os.environ.copy()
    try:
        os.environ.update(overrides)
        yield
    finally:
        os.environ.clear()
        os.environ.update(original)
