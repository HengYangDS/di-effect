"""control-plane config loading.

Responsibility: Load control-plane score and git configs from repo or overrides.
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
from di_effect_cli.agents.io.paths import get_paths
from di_effect_core.exceptions.config import ConfigError
from di_effect_tooling.config.files import load_config_mapping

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
    """Load control-plane score configuration.

    Args:
        config_path (Optional[str]): Optional override TOML path.

    Returns:
        Dict[str, Any]: Effective score config mapping.
    """
    return _load_agent_config(
        config_path=config_path,
        fallback_path=get_paths().root / '.config' / 'tooling' / 'agents' / 'score.toml',
        defaults=DEFAULT_SCORE_CONFIG,
        invalid_extension_error='control-plane score config must be a .toml file.',
    )


def load_git_config(config_path: Optional[str]) -> Dict[str, Any]:
    """Load control-plane git configuration.

    Args:
        config_path (Optional[str]): Optional override TOML path.

    Returns:
        Dict[str, Any]: Effective git config mapping.
    """
    return _load_agent_config(
        config_path=config_path,
        fallback_path=get_paths().root / '.config' / 'tooling' / 'agents' / 'git.toml',
        defaults=DEFAULT_GIT_CONFIG,
        invalid_extension_error='control-plane git config must be a .toml file.',
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _load_agent_config(
    *,
    config_path: Optional[str],
    fallback_path: Path,
    defaults: Dict[str, Any],
    invalid_extension_error: str,
) -> Dict[str, Any]:
    """Load and merge agent config from override and fallback TOML files.

    Args:
        config_path (Optional[str]): Optional override TOML path.
        fallback_path (Path): Repo fallback config path.
        defaults (Dict[str, Any]): Default config mapping.
        invalid_extension_error (str): Error message for unsupported override suffix.

    Returns:
        Dict[str, Any]: Merged config mapping.

    Raises:
        ConfigError: If override path is not TOML.
    """
    candidate_paths: List[Path] = []
    if config_path:
        candidate = Path(config_path).expanduser()
        if candidate.suffix.lower() != '.toml':
            raise ConfigError(invalid_extension_error)
        candidate_paths.append(candidate)
    candidate_paths.append(fallback_path)

    for path in candidate_paths:
        data = _load_toml_mapping(path)
        if data is not None:
            return _merge_config(defaults, data)
    return dict(defaults)


def _load_toml_mapping(path: Path) -> Optional[Dict[str, Any]]:
    """Load TOML mapping safely for optional config files.

    Args:
        path (Path): Candidate TOML path.

    Returns:
        Optional[Dict[str, Any]]: Parsed mapping when available and valid.
    """
    if path.suffix.lower() != '.toml':
        return None
    try:
        resolved = path.resolve()
    except OSError:
        return None
    if not resolved.is_file():
        return None
    try:
        return load_config_mapping(resolved, section=None)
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

