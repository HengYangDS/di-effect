"""File-based config loaders.

Responsibility: Load configuration mappings from file formats so behavior stays consistent.
Usage: Use to parse JSON, TOML, and .env files.
Boundary: No merge policy or precedence rules.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Any
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional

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
        path: File path to read.
    Returns:
        Dictionary of config values.
    Raises:
        _ConfigError: If reading or parsing fails.
    """
    return _load_mapping_file(
        path,
        json.load,
        mode='r',
        encoding=DEFAULT_ENCODING,
        read_error='Failed to read JSON config file',
        parse_error='Failed to parse JSON config file',
        mapping_error='JSON config must be a mapping',
    )


def load_toml_file(path: str) -> Dict[str, Any]:
    """Load a TOML config file into a mapping.

    Args:
        path: File path to read.
    Returns:
        Dictionary of config values.
    Raises:
        _ConfigError: If reading or parsing fails.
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
        path: File path to read.
    Returns:
        Dictionary of environment values.
    Raises:
        _ConfigError: If loading fails or dependency is missing.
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


# ============================================================================
# Private Helpers
# ============================================================================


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
    """Load mapping file."""
    try:
        if encoding is None:
            with open(path, mode) as handle:
                data = loader(handle)
        else:
            with open(path, mode, encoding=encoding) as handle:
                data = loader(handle)
    except OSError as exc:
        raise _ConfigError(read_error, path=path) from exc
    except ValueError as exc:
        raise _ConfigError(parse_error, path=path) from exc
    if not isinstance(data, Mapping):
        raise _ConfigError(mapping_error, path=path)
    return dict(data)
