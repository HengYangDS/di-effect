"""Private pre-commit planning config helpers."""

# ============================================================================
# Imports
# ============================================================================

import shutil
from pathlib import Path
from typing import List
from typing import Optional

from _hook.repo.surfaces.settings import load_repo_hook_settings_module

# ============================================================================
# Types and Constants
# ============================================================================

hook_settings = load_repo_hook_settings_module('pre_commit')

# ============================================================================
# Private Helpers
# ============================================================================


def _pre_commit_command() -> Optional[List[str]]:
    """Return a pre-commit invocation command if available."""
    if shutil.which('pre-commit'):
        return ['pre-commit']
    return None


def _pre_commit_profile_is_full() -> bool:
    """Return whether the canonical pre-commit profile requests full proof."""
    return hook_settings.hook_pre_commit_proof() in {'full', 'full-root'}


def _resolve_pre_commit_config_path(
    repo_root: Path,
    *,
    fast_config_relative: Path,
) -> Path:
    """Return the fast-lane config by default and fall back to the full config."""
    root_config = repo_root / '.pre-commit-config.yaml'
    fast_config = repo_root / fast_config_relative
    if not _pre_commit_profile_is_full() and fast_config.exists():
        return fast_config
    return root_config


def _use_scoped_pre_commit_runner(config_path: Path, *, fast_config_relative: Path) -> bool:
    """Return whether the fast scoped runner should execute this config."""
    return config_path.name == fast_config_relative.name


def _docker_pre_commit_config_arg(repo_root: Path, config_path: Path) -> str:
    """Return a docker-friendly config path rooted at the mounted repository."""
    try:
        return config_path.relative_to(repo_root).as_posix()
    except ValueError:
        return config_path.as_posix()
