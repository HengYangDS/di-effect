"""Repo virtualenv path helpers.

Responsibility: Resolve venv paths under var/venvs.
Usage: Call resolve_venv_root/resolve_venv_path for venv paths.
Boundary: Path resolution only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.layout import VAR_DIRNAME
from di_effect_tooling.repo.layout import VENV_DIRNAME
from di_effect_tooling.repo.paths._shared import _normalize_subdir
from di_effect_tooling.repo.paths.var import resolve_var_subdir

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resolve_venv_path',
    'resolve_venv_root',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_venv_root(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    venv_dirname: str = VENV_DIRNAME,
) -> Path:
    """Resolve the repo venv root directory.

    Args:
        root (Path): Repository root.
        var_dirname (str): Var directory name override.
        venv_dirname (str): Venv directory name override.

    Returns:
        Path: Resolved venv root path.
    """
    return resolve_var_subdir(root, venv_dirname, var_dirname=var_dirname)


def resolve_venv_path(
    root: Path,
    name: str,
    *,
    var_dirname: str = VAR_DIRNAME,
    venv_dirname: str = VENV_DIRNAME,
) -> Path:
    """Resolve a named venv directory under the repo.

    Args:
        root (Path): Repository root.
        name (str): Venv name.
        var_dirname (str): Var directory name override.
        venv_dirname (str): Venv directory name override.

    Returns:
        Path: Resolved venv path.
    """
    return resolve_venv_root(
        root,
        var_dirname=var_dirname,
        venv_dirname=venv_dirname,
    ) / _normalize_subdir(name)
