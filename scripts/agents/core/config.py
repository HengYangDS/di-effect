"""ACP-2 config loading."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from di_effect_core.exceptions.config import ConfigError
from di_effect_stdlib.config.loaders.files import load_json_file
from di_effect_stdlib.config.loaders.files import load_toml_file
from scripts.agents.core.constants import DEFAULT_GIT_CONFIG
from scripts.agents.core.constants import DEFAULT_SCORE_CONFIG
from scripts.agents.core.paths import _paths

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_load_git_config',
    '_load_score_config',
]

# ============================================================================
# Helpers
# ============================================================================


def _load_config_mapping(path: Path) -> Optional[Dict[str, Any]]:
    try:
        if path.suffix.lower() == '.toml':
            return load_toml_file(str(path))
        return load_json_file(str(path))
    except (OSError, ValueError, ConfigError):
        return None


def _merge_score_config(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    merged: Dict[str, Any] = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            merged[key] = _merge_score_config(base[key], value)
        else:
            merged[key] = value
    return merged


def _load_score_config(config_path: Optional[str]) -> Dict[str, Any]:
    candidate_paths: List[Path] = []
    if config_path:
        candidate_paths.append(Path(config_path).expanduser())
    candidate_paths.append(_paths().root / '.config' / 'tooling' / 'agents' / 'score.toml')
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
        return _merge_score_config(DEFAULT_SCORE_CONFIG, data)
    return dict(DEFAULT_SCORE_CONFIG)


def _load_git_config(config_path: Optional[str]) -> Dict[str, Any]:
    candidate_paths: List[Path] = []
    if config_path:
        candidate_paths.append(Path(config_path).expanduser())
    candidate_paths.append(_paths().root / '.config' / 'tooling' / 'agents' / 'git.toml')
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
        return _merge_score_config(DEFAULT_GIT_CONFIG, data)
    return dict(DEFAULT_GIT_CONFIG)
