"""File-based config loaders.

Responsibility: Load configuration mappings from file formats so behavior stays consistent.
Usage: Use to parse JSON, TOML, and .env files.
Boundary: No merge policy or precedence rules.
"""

# ============================================================================
# Imports
# ============================================================================

import builtins
import json
from typing import Any
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_compat.toml import tomllib
from di_effect_core.constants import DEFAULT_ENCODING
from di_effect_core.exceptions.config import ConfigError as _ConfigError
from di_effect_core.optional.core import optional
from di_effect_core.optional.core import optional_available

# ============================================================================
# Dependency Guard
# ============================================================================

_DOTENV = optional('python-dotenv', import_path='dotenv')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_env_file_fallback',
    'load_env_file',
    'load_json_file',
    'load_toml_file',
]

# ============================================================================
# Public API
# ============================================================================


def load_json_file(path: str) -> Dict[str, Any]:
    """Load a JSON config file into a mapping.

    Args:
        path (str): File path to read.

    Returns:
        Dict[str, Any]: Dictionary of config values.
    """
    return _load_mapping_file(
        path,
        json.load,
        mode='r',
        encoding='utf-8-sig',
        read_error='Failed to read JSON config file',
        parse_error='Failed to parse JSON config file',
        mapping_error='JSON config must be a mapping',
    )


def load_toml_file(path: str) -> Dict[str, Any]:
    """Load a TOML config file into a mapping.

    Args:
        path (str): File path to read.

    Returns:
        Dict[str, Any]: Dictionary of config values.
    """
    return _load_mapping_file(
        path,
        tomllib.load,
        mode='rb',
        encoding=None,
        read_error='Failed to read TOML config file',
        parse_error='Failed to parse TOML config file',
        mapping_error='TOML config must be a mapping',
    )


def load_env_file(path: str) -> Dict[str, str]:
    """Load a .env file into a mapping (requires python-dotenv).

    Args:
        path (str): File path to read.

    Returns:
        Dict[str, str]: Dictionary of environment values.

    Raises:
        _ConfigError: Raised when the operation fails.
    """
    if not optional_available(_DOTENV):
        raise _ConfigError(
            'python-dotenv is required to load .env files',
            path=path,
            dependency='python-dotenv',
        )
    try:
        dotenv = _DOTENV.require('load_env_file')
        values = dotenv.dotenv_values(path)
    except OSError as exc:
        raise _ConfigError('Failed to read .env file', path=path) from exc
    except (AttributeError, RuntimeError, TypeError, ValueError) as exc:
        raise _ConfigError('Failed to parse .env file', path=path) from exc
    return {k: v for k, v in values.items() if k}


def load_env_file_fallback(path: str) -> Dict[str, str]:
    """Load a .env file with a minimal fallback parser.

    Args:
        path (str): File path to read.

    Returns:
        Dict[str, str]: Dictionary of environment values.

    Raises:
        _ConfigError: Raised when the operation fails.
    """
    try:
        return load_env_file(path)
    except _ConfigError as exc:
        if exc.context.get('dependency') == 'python-dotenv':
            return _parse_env_fallback(path)
        raise


# ============================================================================
# Private Helpers
# ============================================================================


def _open_file(*args: Any, **kwargs: Any) -> Any:
    """Delegate file opening to builtins for monkeypatch compatibility.

    Args:
        *args (Any): Positional arguments forwarded to ``builtins.open``.
        **kwargs (Any): Keyword arguments forwarded to ``builtins.open``.

    Returns:
        Any: File handle returned by ``builtins.open``.
    """
    opener = cast(Callable[..., Any], builtins.open)
    return opener(*args, **kwargs)


def _load_mapping_file(
    path: str,
    loader: Callable[[Any], Any],
    *,
    mode: str,
    encoding: Optional[str],
    read_error: str,
    parse_error: str,
    mapping_error: str,
) -> Dict[str, Any]:
    """Load mapping file.

    Args:
        path (str): Filesystem path.
        loader (Callable[[Any], Any]): Input loader.
        mode (str): Input mode.
        encoding (Optional[str]): Input encoding.
        read_error (str): Input read error.
        parse_error (str): Input parse error.
        mapping_error (str): Input mapping error.

    Returns:
        Dict[str, Any]: Computed result.

    Raises:
        _ConfigError: Raised when the operation fails.
    """
    try:
        if encoding is None:
            with _open_file(path, mode) as handle:
                data = loader(handle)
        else:
            with _open_file(path, mode, encoding=encoding) as handle:
                data = loader(handle)
    except OSError as exc:
        raise _ConfigError(read_error, path=path) from exc
    except ValueError as exc:
        raise _ConfigError(parse_error, path=path) from exc
    if not isinstance(data, Mapping):
        raise _ConfigError(mapping_error, path=path)
    return dict(data)


def _parse_env_fallback(path: str) -> Dict[str, str]:
    """Parse a .env file using a minimal parser.

    Args:
        path (str): Filesystem path.

    Returns:
        Dict[str, str]: Computed result.

    Raises:
        _ConfigError: Raised when the operation fails.
    """
    values: Dict[str, str] = {}
    try:
        with _open_file(path, 'r', encoding=DEFAULT_ENCODING) as handle:
            lines = handle.read().splitlines()
    except FileNotFoundError:
        return values
    except OSError as exc:
        raise _ConfigError('Failed to read .env file', path=path) from exc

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


# ============================================================================
# Module State
# ============================================================================

globals()['open'] = _open_file
