"""Dotenv file helpers.

Responsibility: load environment-variable mappings from ``.env`` files.
Usage: import directly from this module for dotenv parsing behavior.
Boundary: dotenv parsing only.
"""

# ============================================================================
# Imports
# ============================================================================

import builtins
from collections.abc import Callable
from typing import TYPE_CHECKING
from typing import Protocol
from typing import cast

from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_core.optional.core import OptionalDependency
from di_effect_core.optional.core import optional_available
from di_effect_stdlib.dependencies import stdlib_optional_dependency
from di_effect_stdlib.registry import DEPENDENCY_DOTENV

if TYPE_CHECKING:
    from contextlib import AbstractContextManager

# ============================================================================
# Types and Constants
# ============================================================================

_DOTENV = stdlib_optional_dependency(DEPENDENCY_DOTENV)

# ============================================================================
# Public API
# ============================================================================


def load_env_file(
    path: str,
    *,
    dotenv_dependency: OptionalDependency | None = None,
) -> dict[str, str]:
    """Load a ``.env`` file into a mapping using ``python-dotenv`` when available."""
    active_dotenv = _DOTENV if dotenv_dependency is None else dotenv_dependency
    if not optional_available(active_dotenv):
        raise ConfigError(
            'python-dotenv is required to load .env files',
            path=path,
            dependency='python-dotenv',
        )
    try:
        dotenv = active_dotenv.require('load_env_file')
        values = dotenv.dotenv_values(path)
    except OSError as exc:
        raise ConfigError('Failed to read .env file', path=path) from exc
    except (AttributeError, RuntimeError, TypeError, ValueError) as exc:
        raise ConfigError('Failed to parse .env file', path=path) from exc
    return {key: value for key, value in values.items() if key}


def load_env_file_fallback(
    path: str,
    *,
    load_env_file_fn: Callable[[str], dict[str, str]] | None = None,
    open_file_fn: Callable[..., object] | None = None,
) -> dict[str, str]:
    """Load a ``.env`` file with a minimal fallback parser."""
    load_env = load_env_file if load_env_file_fn is None else load_env_file_fn
    try:
        return load_env(path)
    except ConfigError as exc:
        if exc.context.get('dependency') == 'python-dotenv':
            return _parse_env_fallback(path, open_file_fn=open_file_fn or _open_file)
        raise


# ============================================================================
# Private Helpers
# ============================================================================


class _TextReader(Protocol):
    """Minimal text reader returned by the fallback opener."""

    def read(self) -> str:
        """Read all text."""
        ...


def _open_file(*args: object, **kwargs: object) -> object:
    """Delegate file opening to ``builtins.open`` for focused tests."""
    opener = cast('Callable[..., object]', builtins.open)
    return opener(*args, **kwargs)


def _parse_env_fallback(
    path: str,
    *,
    open_file_fn: Callable[..., object] = _open_file,
) -> dict[str, str]:
    """Parse a ``.env`` file using a minimal parser."""
    values: dict[str, str] = {}
    try:
        opened = cast(
            'AbstractContextManager[_TextReader]',
            open_file_fn(path, 'r', encoding=DEFAULT_ENCODING),
        )
        with opened as handle:
            lines = handle.read().splitlines()
    except FileNotFoundError:
        return values
    except OSError as exc:
        raise ConfigError('Failed to read .env file', path=path) from exc

    for raw in lines:
        line = raw.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        if not key:
            continue
        value = value.strip()
        if value and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]
        values[key] = value
    return values
