"""Tracked env path resolution helpers.

Responsibility: Resolve canonical env-file paths and layered env-file selections.
Usage: Import explicit resolution helpers from di_effect_tooling.repo.env.resolution.
Boundary: No env-file parsing or runtime env mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Optional
from typing import Tuple
from typing import Union

from di_effect_tooling.repo.control_plane.paths import resolve_primary_checkout_root
from di_effect_tooling.repo.env.paths import INTEGRATION_ENV_EXAMPLE_REL_PATH
from di_effect_tooling.repo.env.paths import INTEGRATION_ENV_LOCAL_REL_PATH
from di_effect_tooling.repo.env.paths import TOOLS_ENV_EXAMPLE_REL_PATH
from di_effect_tooling.repo.env.paths import TOOLS_ENV_LOCAL_REL
from di_effect_tooling.repo.env.paths import TOOLS_ENV_LOCAL_REL_PATH

# ============================================================================
# Public API
# ============================================================================


def resolve_env_file(root: Path, env_file: Optional[str] = None) -> Optional[Path]:
    """Resolve the integration env file path."""
    if env_file:
        return resolve_override_path(root, env_file)
    candidate = root / INTEGRATION_ENV_LOCAL_REL_PATH
    if candidate.exists():
        return candidate
    candidate = root / INTEGRATION_ENV_EXAMPLE_REL_PATH
    if candidate.exists():
        return candidate
    return None


def resolve_env_file_layers(root: Path, env_file: Optional[str] = None) -> Tuple[Path, ...]:
    """Resolve integration env files in merge order.

    Local integration overrides are intentionally sparse. When the canonical local file is used,
    merge the tracked example first so missing keys still inherit portable defaults.
    """
    example_path = (root / INTEGRATION_ENV_EXAMPLE_REL_PATH).resolve()
    local_path = (root / INTEGRATION_ENV_LOCAL_REL_PATH).resolve()
    if env_file:
        resolved = resolve_override_path(root, env_file)
        if resolved == local_path:
            layers = []
            if example_path.is_file():
                layers.append(example_path)
            if local_path.is_file():
                layers.append(local_path)
            if layers:
                return tuple(layers)
        return (resolved,)

    layers = []
    if example_path.is_file():
        layers.append(example_path)
    if local_path.is_file():
        layers.append(local_path)
    return tuple(layers)


def resolve_tools_env_file(root: Path, env_file: Optional[str] = None) -> Optional[Path]:
    """Resolve the tools env file path."""
    if env_file:
        return resolve_override_path(root, env_file)
    candidate = root / TOOLS_ENV_LOCAL_REL_PATH
    if candidate.exists():
        return candidate
    primary_local_candidate = _resolve_primary_tools_env_local_path(root)
    if primary_local_candidate is not None:
        return primary_local_candidate
    candidate = root / TOOLS_ENV_EXAMPLE_REL_PATH
    if candidate.exists():
        return candidate
    return None


def resolve_tools_env_cli_file(root: Path, env_file: Optional[str]) -> Optional[Path]:
    """Resolve a tools env CLI option using canonical default-selection semantics."""
    return resolve_tools_env_file(
        root,
        normalize_env_file_override(env_file, default_value=TOOLS_ENV_LOCAL_REL),
    )


def resolve_override_path(root: Path, env_file: str) -> Path:
    """Resolve one explicit env-file override relative to repo root when needed."""
    path = Path(str(env_file)).expanduser()
    if path.is_absolute():
        return path.resolve()
    return (root / path).resolve()


def normalize_env_file_override(
    env_file: Optional[str],
    *,
    default_value: Optional[str] = None,
) -> Optional[str]:
    """Normalize one env-file override while preserving resolver fallback semantics."""
    text = str(env_file or '').strip()
    if not text:
        return None
    default_text = str(default_value or '').strip()
    if default_text and text == default_text:
        return None
    return text


def normalize_resolved_env_paths(
    resolved: Optional[Union[Path, Tuple[Path, ...]]],
) -> Tuple[Path, ...]:
    """Normalize one resolver result into an ordered tuple of paths."""
    if resolved is None:
        return ()
    if isinstance(resolved, Path):
        return (resolved,)
    return tuple(path for path in resolved if isinstance(path, Path))


def repo_env_candidate_paths(root: Path) -> Tuple[Path, ...]:
    """Return portable repo env fallback files in precedence order."""
    candidates = []
    local_tools_env = (root / TOOLS_ENV_LOCAL_REL_PATH).resolve()
    if local_tools_env.is_file():
        candidates.append(local_tools_env)
    else:
        primary_tools_env = _resolve_primary_tools_env_local_path(root)
        if primary_tools_env is not None and primary_tools_env not in candidates:
            candidates.append(primary_tools_env)
    for rel_path in (TOOLS_ENV_EXAMPLE_REL_PATH, INTEGRATION_ENV_EXAMPLE_REL_PATH):
        resolved = (root / rel_path).resolve()
        if resolved not in candidates:
            candidates.append(resolved)
    return tuple(candidates)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_primary_tools_env_local_path(root: Path) -> Optional[Path]:
    primary_root = _resolve_primary_worktree_root(root)
    if primary_root is None or _same_path(primary_root, root):
        return None
    candidate = (primary_root / TOOLS_ENV_LOCAL_REL_PATH).resolve()
    if candidate.is_file():
        return candidate
    return None


def _resolve_primary_worktree_root(root: Path) -> Optional[Path]:
    resolved_root = Path(root).resolve()
    git_marker = resolved_root / '.git'
    if not resolved_root.is_dir() or not git_marker.exists():
        return None
    try:
        return resolve_primary_checkout_root(resolved_root)
    except (OSError, RuntimeError, ValueError):
        return None


def _same_path(left: Path, right: Path) -> bool:
    return os.path.normcase(str(left.resolve())) == os.path.normcase(str(right.resolve()))
