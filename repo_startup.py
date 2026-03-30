"""Repo path bootstrap helpers.

Responsibility: Add the current checkout root and package src paths to sys.path.
Usage: Import from root startup hooks such as conftest, sitecustomize, or scripts bootstrap.
Boundary: Only mutates local interpreter import paths; no external commands or user I/O.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import List

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'bootstrap_repo_paths',
    'repo_package_src_paths',
]

# ============================================================================
# Public API
# ============================================================================


def repo_package_src_paths(repo_root: Path) -> List[Path]:
    """Return package src paths under one repo root."""
    packages_dir = repo_root / 'packages'
    if not packages_dir.is_dir():
        return []

    paths: List[Path] = []
    for entry in sorted(packages_dir.iterdir()):
        src = entry / 'src'
        if src.is_dir():
            paths.append(src)
    return paths


def bootstrap_repo_paths(repo_root: Path) -> None:
    """Prepend one repo root and its package src paths to sys.path."""
    root_value = str(repo_root)
    if root_value not in sys.path:
        sys.path.insert(0, root_value)

    for src in repo_package_src_paths(repo_root):
        src_value = str(src)
        if src_value not in sys.path:
            sys.path.insert(0, src_value)
