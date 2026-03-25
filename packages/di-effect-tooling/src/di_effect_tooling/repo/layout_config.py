"""Repo layout override configuration helpers.

Responsibility: Load optional repo layout overrides from config files.
Usage: Call load_layout_overrides when a tool wants explicit overrides.
Boundary: No implicit IO at import time; callers opt into loading.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional
from typing import Union

from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.config.files import load_config_mapping
from di_effect_tooling.config.files import resolve_config_path
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DEFAULT_LAYOUT_CONFIG_ENV',
    'DEFAULT_LAYOUT_CONFIG_REL',
    'load_layout_overrides',
    'resolve_layout_config_path',
]

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_LAYOUT_CONFIG_ENV = 'DI_EFFECT_REPO_LAYOUT_CONFIG'
DEFAULT_LAYOUT_CONFIG_REL = Path('.config') / 'tooling' / 'repo' / 'layout.toml'

# ============================================================================
# Public API
# ============================================================================


def resolve_layout_config_path(
    root: Optional[Path] = None,
    *,
    env_key: str = DEFAULT_LAYOUT_CONFIG_ENV,
    default_rel: Path = DEFAULT_LAYOUT_CONFIG_REL,
) -> Optional[Path]:
    """Resolve the repo layout config path when available.

    Args:
        root (Optional[Path]): Repository root override.
        env_key (str): Environment variable override key.
        default_rel (Path): Default relative config path.

    Returns:
        Optional[Path]: Resolved config path when found.
    """
    env_value = os.environ.get(env_key)
    if env_value:
        return Path(env_value).expanduser().resolve()
    base = root or repo_root()
    candidate = (base / default_rel).resolve()
    if candidate.exists():
        return candidate
    return None


def load_layout_overrides(
    path: Optional[Union[str, Path]] = None,
    *,
    root: Optional[Path] = None,
) -> Dict[str, str]:
    """Load layout overrides from a TOML/JSON config file.

    Args:
        path (Optional[Union[str, Path]]): Explicit config path override.
        root (Optional[Path]): Repository root override for relative paths.

    Returns:
        Dict[str, str]: Mapping of override keys to string values.
    """
    resolved = _resolve_override_path(path, root=root)
    if resolved is None:
        return {}
    data = load_config_mapping(resolved, section=None, base=root)
    return _coerce_layout_mapping(data)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_override_path(
    path: Optional[Union[str, Path]],
    *,
    root: Optional[Path],
) -> Optional[Path]:
    """Resolve the override path from explicit or default settings.

    Args:
        path (Optional[Union[str, Path]]): Explicit config path override.
        root (Optional[Path]): Repository root for resolving defaults.

    Returns:
        Optional[Path]: Resolved override path when present.
    """
    if path is None:
        return resolve_layout_config_path(root)
    return resolve_config_path(path, base=root)


def _coerce_layout_mapping(data: Mapping[str, object]) -> Dict[str, str]:
    """Validate and coerce layout override values to strings.

    Args:
        data (Mapping[str, object]): Raw config mapping.

    Returns:
        Dict[str, str]: Normalized layout overrides.

    Raises:
        ConfigError: If any override value is not a string.
    """
    resolved: Dict[str, str] = {}
    for key, value in data.items():
        if key == 'meta' and isinstance(value, Mapping):
            continue
        if value is None:
            continue
        if not isinstance(value, str):
            raise ConfigError('Layout override values must be strings', key=key)
        resolved[key] = value
    return resolved
