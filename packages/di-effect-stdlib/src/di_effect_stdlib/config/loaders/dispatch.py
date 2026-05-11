"""Config loader dispatch utilities.

Responsibility: Build loader maps and dispatch config files by extension so resolution stays explicit.
Usage: Use to assemble file loaders before dispatching config file loading.
Boundary: No parsing implementation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import NoReturn
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_stdlib.config.loaders.formats.dotenv import load_env_file
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping

# ============================================================================
# Public API
# ============================================================================


def build_config_loaders(
    *,
    include_defaults: bool = True,
    extra_loaders: Optional[Mapping[str, Callable[[str], Mapping[str, object]]]] = None,
) -> Dict[str, Callable[[str], Mapping[str, object]]]:
    """Return a loader registry for config file extensions."""
    loaders: Dict[str, Callable[[str], Mapping[str, object]]] = {}
    if include_defaults:
        for ext, loader in _DEFAULT_LOADERS:
            loaders[ext] = loader
    if extra_loaders:
        for ext, loader in extra_loaders.items():
            loaders[_normalize_extension(ext)] = _wrap_loader(loader)
    return loaders


def register_config_loader(extension: str, loader: Callable[[str], Mapping[str, object]]) -> None:
    """Register a file loader for a config extension."""
    del extension, loader
    raise RuntimeError(
        'Global config loader registry was removed. '
        'Use build_config_loaders() to assemble an explicit registry.'
    )


def list_config_loaders() -> NoReturn:
    """Return registered config loaders by file extension."""
    raise RuntimeError(
        'Global config loader registry was removed. '
        'Use build_config_loaders() to assemble an explicit registry.'
    )


def reset_config_loaders() -> None:
    """Reset config loaders to the defaults."""
    raise RuntimeError('Global config loader registry was removed; nothing to reset.')


def load_config_file(
    path: str,
    *,
    loaders: Mapping[str, Callable[[str], Mapping[str, object]]],
) -> Dict[str, object]:
    """Load a config file by extension (.toml, .json, .env)."""
    if not isinstance(loaders, Mapping):
        raise ConfigError('Config loaders must be a mapping', path=path)
    ext = Path(path).suffix
    if not ext:
        raise ConfigError('Config file extension is required', path=path)
    loader = loaders.get(ext.lower())
    if loader is None:
        raise ConfigError(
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
    """Normalize extension."""
    ext = normalize_non_empty_str(extension, field='extension', lower=True)
    if not ext.startswith('.'):
        ext = f'.{ext}'
    return ext


def _wrap_loader(
    loader: Callable[[str], Mapping[str, object]],
) -> Callable[[str], Mapping[str, object]]:
    """Wrap loaders to return a concrete dict for consistency."""

    def _wrapped(path: str) -> Mapping[str, object]:
        return dict(loader(path))

    return _wrapped


# ============================================================================
# Module State
# ============================================================================

_DEFAULT_LOADERS: Sequence[Tuple[str, Callable[[str], Mapping[str, object]]]] = (
    ('.json', load_json_mapping),
    ('.toml', load_toml_mapping),
    ('.env', load_env_file),
)
