"""MCP path helpers.

Responsibility: Resolve repo paths and pythonpath for MCP tooling.
Usage: Call repo_root/build_repo_pythonpath for MCP config generation.
Boundary: Path resolution only; no filesystem writes.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Optional

from di_effect_tooling.repo.paths.strings import normalize_slash_path as normalize_slash_path_source
from di_effect_tooling.repo.pythonpath import build_pythonpath
from di_effect_tooling.repo.root import repo_root as repo_root_source

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_repo_pythonpath',
    'normalize_pythonpath',
    'normalize_slash_path',
    'repo_root',
    'resolve_repo_root',
]

# ============================================================================
# Public API
# ============================================================================


def repo_root() -> Path:
    """Return the repository root path.

    Returns:
        Path: Repository root path.
    """
    return repo_root_source()


def resolve_repo_root(value: Optional[str] = None) -> Path:
    """Resolve a repo root override or fall back to the canonical root.

    Args:
        value (Optional[str]): Repo root override.

    Returns:
        Path: Resolved repository root path.
    """
    if value:
        return Path(value).expanduser().resolve()
    return repo_root()


def build_repo_pythonpath(root: Optional[Path] = None) -> str:
    """Return the repo PYTHONPATH string.

    Args:
        root (Optional[Path]): Repository root override.

    Returns:
        str: PYTHONPATH string.
    """
    return build_pythonpath(root or repo_root())


def normalize_slash_path(value: str) -> str:
    """Normalize path separators to forward slashes.

    Args:
        value (str): Path string.

    Returns:
        str: Normalized path string.
    """
    return normalize_slash_path_source(value)


def normalize_pythonpath(value: str) -> str:
    """Normalize each entry in a PATH-like string to forward slashes.

    Args:
        value (str): PATH-like string.

    Returns:
        str: Normalized PYTHONPATH string.
    """
    if not value:
        return value
    parts = [part for part in value.split(os.pathsep) if part]
    normalized = [normalize_slash_path(part) for part in parts]
    return os.pathsep.join(normalized)
