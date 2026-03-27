"""Config loader registry utilities.

Responsibility: Build loader registries for config file extensions so resolution stays explicit.
Usage: Use to assemble file loaders before calling load_config_file.
Boundary: No parsing implementation.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import NoReturn
from typing import Optional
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
    'build_config_loaders',
    'load_config_file',
    'list_config_loaders',
    'register_config_loader',
    'reset_config_loaders',
]

# ============================================================================
# Public API
# ============================================================================


def build_config_loaders(
    *,
    include_defaults: bool = True,
    extra_loaders: Optional[Mapping[str, Callable[[str], Mapping[str, object]]]] = None,
) -> Dict[str, Callable[[str], Mapping[str, object]]]:
    """Return a loader registry for config file extensions.

    Args:
        include_defaults (bool): Whether to include the built-in loaders.
        extra_loaders (Optional[Mapping[str, Callable[[str], Mapping[str, object]]]]): Optional extension->loader overrides to apply.

    Returns:
        Dict[str, Callable[[str], Mapping[str, object]]]: Mapping of normalized extensions to loader callables.
    """
    loaders: Dict[str, Callable[[str], Mapping[str, object]]] = {}
    if include_defaults:
        for ext, loader in _DEFAULT_LOADERS:
            loaders[ext] = loader
    if extra_loaders:
        for ext, loader in extra_loaders.items():
            loaders[_normalize_extension(ext)] = _wrap_loader(loader)
    return loaders


def register_config_loader(extension: str, loader: Callable[[str], Mapping[str, object]]) -> None:
    """Register a file loader for a config extension.

    Args:
        extension (str): File extension to register (e.g., ".json").
        loader (Callable[[str], Mapping[str, object]]): Loader callable returning a mapping.

    Raises:
        RuntimeError: Global config loader registry is not supported.
    """
    del extension, loader
    raise RuntimeError(
        'Global config loader registry was removed. '
        'Use build_config_loaders() to assemble an explicit registry.'
    )


def list_config_loaders() -> NoReturn:
    """Return registered config loaders by file extension.

    Raises:
        RuntimeError: Raised when the operation fails.
    """
    raise RuntimeError(
        'Global config loader registry was removed. '
        'Use build_config_loaders() to assemble an explicit registry.'
    )


def reset_config_loaders() -> None:
    """Reset config loaders to the defaults.

    Raises:
        RuntimeError: Global config loader registry is not supported.

    Notes:
        Restores the built-in loader registry and marks it ready.
    """
    raise RuntimeError('Global config loader registry was removed; nothing to reset.')


def load_config_file(
    path: str,
    *,
    loaders: Mapping[str, Callable[[str], Mapping[str, object]]],
) -> Dict[str, object]:
    """Load a config file by extension (.toml, .json, .env).

    Args:
        path (str): File path to load.
        loaders (Mapping[str, Callable[[str], Mapping[str, object]]]): Mapping of file extensions to loader callables.

    Returns:
        Dict[str, object]: Mapping of configuration values.

    Raises:
        _ConfigError: Raised when the operation fails.
    """
    if not isinstance(loaders, Mapping):
        raise _ConfigError('Config loaders must be a mapping', path=path)
    _, ext = os.path.splitext(path)
    if not ext:
        raise _ConfigError('Config file extension is required', path=path)
    loader = loaders.get(ext.lower())
    if loader is None:
        raise _ConfigError(
            'Unsupported config file extension',
            path=path,
            extension=ext,
            supported=tuple(sorted(loaders)),
        )
    return dict(loader(path))


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_extension(extension: str) -> str:
    """Normalize extension.

    Args:
        extension (str): Input extension.

    Returns:
        str: Computed result.
    """
    ext = normalize_non_empty_str(extension, field='extension', lower=True)
    if not ext.startswith('.'):
        ext = '.{0}'.format(ext)
    return ext


def _wrap_loader(
    loader: Callable[[str], Mapping[str, object]],
) -> Callable[[str], Mapping[str, object]]:
    """Wrap loaders to return a concrete dict for consistency.

    Args:
        loader (Callable[[str], Mapping[str, object]]): Input loader.

    Returns:
        Callable[[str], Mapping[str, object]]: Computed result.
    """

    def _wrapped(path: str) -> Mapping[str, object]:
        return dict(loader(path))

    return _wrapped


# ============================================================================
# Module State
# ============================================================================

_DEFAULT_LOADERS: Sequence[Tuple[str, Callable[[str], Mapping[str, object]]]] = (
    ('.json', load_json_file),
    ('.toml', load_toml_file),
    ('.env', load_env_file),
)
