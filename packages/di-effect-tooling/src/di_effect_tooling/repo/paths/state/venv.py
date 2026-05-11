"""Repo virtualenv path helpers.

Responsibility: Resolve venv paths under var/venvs.
Usage: Call resolve_venv_root/resolve_venv_path for venv paths.
Boundary: Path resolution only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.layout.dirnames import VAR_DIRNAME
from di_effect_tooling.repo.layout.dirnames import VENV_DIRNAME
from di_effect_tooling.repo.paths.state.var import resolve_state_dir
from di_effect_tooling.repo.paths.state.var import resolve_state_subdir

# ============================================================================
# Public API
# ============================================================================


def resolve_venv_root(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    venv_dirname: str = VENV_DIRNAME,
) -> Path:
    """Resolve the repo venv root directory."""
    return resolve_state_dir(root, venv_dirname, var_dirname=var_dirname)


def resolve_venv_path(
    root: Path,
    name: str,
    *,
    var_dirname: str = VAR_DIRNAME,
    venv_dirname: str = VENV_DIRNAME,
) -> Path:
    """Resolve a named venv directory under the repo."""
    return resolve_state_subdir(
        root,
        venv_dirname,
        name,
        var_dirname=var_dirname,
    )
