"""ACP-2 config loading.

Responsibility: Load ACP-2 score and git configs from repo or overrides.
Usage: Call load_score_config() or load_git_config() with an optional path.
Boundary: Reads TOML files only; no CLI wiring or persistence.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.agents.core.constants import DEFAULT_GIT_CONFIG
from di_effect_cli.agents.core.constants import DEFAULT_SCORE_CONFIG
from di_effect_cli.agents.core.paths import get_paths
from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.config.loaders.files import load_toml_file

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_git_config',
    'load_score_config',
]

# ============================================================================
# Public API
# ============================================================================


def load_score_config(config_path: Optional[str]) -> Dict[str, Any]:
    """Load the ACP-2 score configuration.

    Args:
        config_path (Optional[str]): Optional TOML path override.

    Returns:
        Dict[str, Any]: Effective score configuration.

    Raises:
        ConfigError: When the override path is not a TOML file.
    """
    candidate_paths: List[Path] = []
    if config_path:
        candidate = Path(config_path).expanduser()
        if candidate.suffix.lower() != '.toml':
            raise ConfigError('ACP-2 score config must be a .toml file.')
        candidate_paths.append(candidate)
    candidate_paths.append(get_paths().root / '.config' / 'tooling' / 'agents' / 'score.toml')
    for path in candidate_paths:
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if not resolved.is_file():
            continue
        data = _load_config_mapping(resolved)
        if data is None:
            continue
        return _merge_config(DEFAULT_SCORE_CONFIG, data)
    return dict(DEFAULT_SCORE_CONFIG)


def load_git_config(config_path: Optional[str]) -> Dict[str, Any]:
    """Load the ACP-2 git configuration.

    Args:
        config_path (Optional[str]): Optional TOML path override.

    Returns:
        Dict[str, Any]: Effective git configuration.

    Raises:
        ConfigError: When the override path is not a TOML file.
    """
    candidate_paths: List[Path] = []
    if config_path:
        candidate = Path(config_path).expanduser()
        if candidate.suffix.lower() != '.toml':
            raise ConfigError('ACP-2 git config must be a .toml file.')
        candidate_paths.append(candidate)
    candidate_paths.append(get_paths().root / '.config' / 'tooling' / 'agents' / 'git.toml')
    for path in candidate_paths:
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if not resolved.is_file():
            continue
        data = _load_config_mapping(resolved)
        if data is None:
            continue
        return _merge_config(DEFAULT_GIT_CONFIG, data)
    return dict(DEFAULT_GIT_CONFIG)


# ============================================================================
# Private Helpers
# ============================================================================


def _load_config_mapping(path: Path) -> Optional[Dict[str, Any]]:
    if path.suffix.lower() != '.toml':
        return None
    try:
        return load_toml_file(str(path))
    except (OSError, ValueError, ConfigError):
        return None


def _merge_config(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    merged: Dict[str, Any] = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            merged[key] = _merge_config(base[key], value)
        else:
            merged[key] = value
    return merged
