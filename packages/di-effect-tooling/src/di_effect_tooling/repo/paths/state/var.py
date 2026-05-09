"""Repo var and state path helpers.

Responsibility: resolve var/ directory paths and named state directories within a repo.
Usage: call resolve_var_dir/resolve_var_subdir or resolve_state_* helpers for var-backed paths.
Boundary: path resolution only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional

from di_effect_tooling.repo.layout.dirnames import VAR_DIRNAME

# ============================================================================
# Public API
# ============================================================================


def normalize_state_segment(name: str) -> str:
    """Normalize one var/state path segment."""
    trimmed = (name or '').strip().strip('/\\')
    if not trimmed:
        raise ValueError('Subdirectory name must not be empty.')
    return trimmed


def resolve_var_dir(root: Path, *, var_dirname: str = VAR_DIRNAME) -> Path:
    """Resolve the repo var directory."""
    return root / var_dirname


def resolve_var_subdir(
    root: Path,
    name: str,
    *,
    var_dirname: str = VAR_DIRNAME,
) -> Path:
    """Resolve a subdirectory under var/."""
    return resolve_var_dir(root, var_dirname=var_dirname) / normalize_state_segment(name)


def resolve_state_dir(root: Path, dirname: str, *, var_dirname: str = VAR_DIRNAME) -> Path:
    """Resolve a named directory directly under ``var/``."""
    return resolve_var_dir(root, var_dirname=var_dirname) / normalize_state_segment(dirname)


def resolve_state_subdir(
    root: Path,
    dirname: str,
    name: str,
    *,
    var_dirname: str = VAR_DIRNAME,
) -> Path:
    """Resolve a normalized subdirectory under a named ``var/`` directory."""
    return resolve_state_dir(root, dirname, var_dirname=var_dirname) / normalize_state_segment(name)


def resolve_nested_state_dir(
    root: Path,
    dirname: str,
    *child_dirnames: str,
    var_dirname: str = VAR_DIRNAME,
) -> Path:
    """Resolve nested directories under a named ``var/`` directory."""
    path = resolve_state_dir(root, dirname, var_dirname=var_dirname)
    for child_dirname in child_dirnames:
        path /= child_dirname
    return path


def var_file_path(
    filename: str,
    subdir: str,
    *,
    var_dirname: str = VAR_DIRNAME,
    root: Optional[Path] = None,
) -> Path:
    """Return a var/ subdir file path (repo-relative by default)."""
    if root is None:
        base = Path(var_dirname) / normalize_state_segment(subdir)
    else:
        base = resolve_var_subdir(root, subdir, var_dirname=var_dirname)
    return base / filename
