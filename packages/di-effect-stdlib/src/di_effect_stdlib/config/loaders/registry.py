"""Config loader registry utilities.

Responsibility: Register and select config loaders by extension so extensions stay centralized.
Usage: Use to register, list, and resolve file loaders.
Boundary: No parsing implementation.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Sequence
from typing import Tuple

from di_effect_core.exceptions.config import ConfigError as _ConfigError
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_stdlib.config.loaders.files import load_env_file
from di_effect_stdlib.config.loaders.files import load_json_file
from di_effect_stdlib.config.loaders.files import load_toml_file

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_config_file',
    'register_config_loader',
    'list_config_loaders',
    'reset_config_loaders',
]

# ============================================================================
# Public API
# ============================================================================


def register_config_loader(extension: str, loader: Callable[[str], Mapping[str, object]]) -> None:
    """Register a file loader for a config extension.

    Args:
        extension: File extension to register (e.g., ".json").
        loader: Loader callable returning a mapping.
    Returns:
        None.
    """
    _ensure_default_config_loaders()
    ext = _normalize_extension(extension)
    _CONFIG_LOADERS[ext] = lambda path: dict(loader(path))


def list_config_loaders() -> Dict[str, Callable[[str], Mapping[str, object]]]:
    """Return registered config loaders by file extension."""
    _ensure_default_config_loaders()
    return dict(_CONFIG_LOADERS)


def reset_config_loaders() -> None:
    """Reset config loaders to the defaults.

    Notes:
        Restores the built-in loader registry and marks it ready.
    """
    global _DEFAULT_LOADERS_READY  # noqa: PLW0603
    _install_default_config_loaders()
    _DEFAULT_LOADERS_READY = True


def load_config_file(path: str) -> Dict[str, object]:
    """Load a config file by extension (.toml, .json, .env).

    Args:
        path: File path to load.
    Returns:
        Mapping of configuration values.
    Raises:
        _ConfigError: If extension is missing or unsupported.
    """
    _ensure_default_config_loaders()
    _, ext = os.path.splitext(path)
    if not ext:
        raise _ConfigError('Config file extension is required', path=path)
    loader = _CONFIG_LOADERS.get(ext.lower())
    if loader is None:
        raise _ConfigError(
            'Unsupported config file extension',
            path=path,
            extension=ext,
            supported=tuple(sorted(_CONFIG_LOADERS)),
        )
    return dict(loader(path))


# ============================================================================
# Private Helpers
# ============================================================================


def _ensure_default_config_loaders() -> None:
    """Ensure default config loaders."""
    global _DEFAULT_LOADERS_READY  # noqa: PLW0603
    if _DEFAULT_LOADERS_READY:
        return
    _install_default_config_loaders()
    _DEFAULT_LOADERS_READY = True


def _install_default_config_loaders() -> None:
    """Internal helper for install default config loaders."""
    _CONFIG_LOADERS.clear()
    for ext, loader in _DEFAULT_LOADERS:
        _CONFIG_LOADERS[ext] = loader


def _normalize_extension(extension: str) -> str:
    """Normalize extension."""
    ext = normalize_non_empty_str(extension, field='extension', lower=True)
    if not ext.startswith('.'):
        ext = '.{0}'.format(ext)
    return ext


# ============================================================================
# Module State
# ============================================================================

_DEFAULT_LOADERS: Sequence[Tuple[str, Callable[[str], Mapping[str, object]]]] = (
    ('.json', load_json_file),
    ('.toml', load_toml_file),
    ('.env', load_env_file),
)

_CONFIG_LOADERS: Dict[str, Callable[[str], Mapping[str, object]]] = {}
_DEFAULT_LOADERS_READY = False
