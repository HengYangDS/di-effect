"""Tracked env file loading helpers.

Responsibility: Parse tracked env files and derive repo-level fallback values.
Usage: Import explicit file-loading helpers from di_effect_tooling.repo.env.files.
Boundary: No env-file path resolution policy or runtime env assembly.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.repo.env.resolution import repo_env_candidate_paths

# ============================================================================
# Public API
# ============================================================================


def load_env_file(path: Path) -> Dict[str, str]:
    """Load key-value pairs from a .env file."""
    values: Dict[str, str] = {}
    if not path.exists():
        return values
    stdlib_values = _load_env_file_stdlib(path)
    if stdlib_values is not None:
        return stdlib_values
    for raw in read_lines(path, encoding='utf-8'):
        line = raw.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, value = line.split('=', 1)
        values[key.strip()] = value.strip()
    return values


def load_repo_env_values(root: Path) -> Dict[str, str]:
    """Load repo env defaults from portable repo env surfaces.

    Earlier files win so one key has one repo-level fallback contract:
    1. tools local env file
    2. tools example env file
    3. integration example env file

    Integration local overrides are intentionally excluded here. Entry points that need
    machine-local integration settings must opt in through ``load_runtime_env`` /
    ``resolve_env_file`` instead of leaking untracked local values into repo-wide defaults.
    """
    values: Dict[str, str] = {}
    for env_path in repo_env_candidate_paths(root):
        loaded = load_env_file(env_path)
        if not loaded:
            continue
        for key, value in loaded.items():
            if key not in values:
                values[key] = value
    return values


def string_env_map(raw: Optional[Mapping[str, str]]) -> Dict[str, str]:
    """Normalize one env mapping to string keys and values."""
    env: Dict[str, str] = {}
    if raw is None:
        return env
    for key, value in raw.items():
        env[str(key)] = str(value)
    return env


def merge_process_env(
    overrides: Optional[Mapping[str, str]] = None,
    *,
    defaults: Optional[Mapping[str, str]] = None,
    source_env: Optional[Mapping[str, str]] = None,
) -> Dict[str, str]:
    """Merge process env with explicit overrides and fallback defaults."""
    env = string_env_map(source_env if source_env is not None else os.environ)
    if overrides:
        env.update(string_env_map(overrides))
    if defaults:
        for key, value in string_env_map(defaults).items():
            env.setdefault(key, value)
    return env


# ============================================================================
# Private Helpers
# ============================================================================


def _load_env_file_stdlib(path: Path) -> Optional[Dict[str, str]]:
    try:
        from di_effect_stdlib.config.loaders.formats.dotenv import load_env_file_fallback
    except ImportError:
        return None
    return load_env_file_fallback(str(path))
