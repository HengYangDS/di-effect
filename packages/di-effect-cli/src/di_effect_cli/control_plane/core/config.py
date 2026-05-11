"""Control-plane config loading.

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

from di_effect_cli.control_plane.core.constants import DEFAULT_GIT_CONFIG
from di_effect_cli.control_plane.core.constants import DEFAULT_SCORE_CONFIG
from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.config.files import load_config_mapping

# ============================================================================
# Public API
# ============================================================================


def load_score_config(config_path: Optional[str]) -> Dict[str, Any]:
    """Load control-plane score configuration."""
    return _load_agent_config(
        config_path=config_path,
        fallback_path=get_paths().root / '.config' / 'tooling' / 'control_plane' / 'score.toml',
        defaults=DEFAULT_SCORE_CONFIG,
        invalid_extension_error='control-plane score config must be a .toml file.',
    )


def load_git_config(config_path: Optional[str]) -> Dict[str, Any]:
    """Load control-plane git configuration."""
    return _load_agent_config(
        config_path=config_path,
        fallback_path=get_paths().root / '.config' / 'tooling' / 'control_plane' / 'git.toml',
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
    """Load and merge agent config from override and fallback TOML files."""
    candidate_paths: List[Path] = []
    if config_path:
        candidate = Path(config_path).expanduser()
        if candidate.suffix.lower() != '.toml':
            raise ConfigError(invalid_extension_error)
        candidate_paths.append(candidate)
    candidate_paths.append(fallback_path)

    for path in candidate_paths:
        if path.suffix.lower() != '.toml':
            continue
        try:
            resolved = path.resolve()
        except OSError:
            continue
        if not resolved.is_file():
            continue
        try:
            payload = load_config_mapping(resolved, section=None)
        except (OSError, ValueError, ConfigError):
            continue
        return _merge_config(defaults, payload)
    return dict(defaults)


def _merge_config(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    merged: Dict[str, Any] = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            merged[key] = _merge_config(base[key], value)
        else:
            merged[key] = value
    return merged
