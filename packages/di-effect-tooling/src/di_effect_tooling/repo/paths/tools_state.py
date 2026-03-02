"""Repo tools state path helpers.

Responsibility: Resolve tool state paths under var/tools.
Usage: Call resolve_tools_state_dir/resolve_tools_state_subdir for tool state paths.
Boundary: Path resolution only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.layout import TOOLS_STATE_DIRNAME
from di_effect_tooling.repo.layout import VAR_DIRNAME
from di_effect_tooling.repo.paths._shared import _normalize_subdir
from di_effect_tooling.repo.paths.var import resolve_var_subdir

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resolve_tools_state_dir',
    'resolve_tools_state_subdir',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_tools_state_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    tools_dirname: str = TOOLS_STATE_DIRNAME,
) -> Path:
    """Resolve the repo tools state directory under var/.

    Args:
        root (Path): Repository root.
        var_dirname (str): Var directory name override.
        tools_dirname (str): Tools directory name override.

    Returns:
        Path: Resolved tools state directory path.
    """
    return resolve_var_subdir(root, tools_dirname, var_dirname=var_dirname)


def resolve_tools_state_subdir(
    root: Path,
    name: str,
    *,
    var_dirname: str = VAR_DIRNAME,
    tools_dirname: str = TOOLS_STATE_DIRNAME,
) -> Path:
    """Resolve a subdirectory under var/tools/.

    Args:
        root (Path): Repository root.
        name (str): Tools state subdirectory name.
        var_dirname (str): Var directory name override.
        tools_dirname (str): Tools directory name override.

    Returns:
        Path: Resolved tools state subdirectory path.
    """
    return resolve_tools_state_dir(
        root,
        var_dirname=var_dirname,
        tools_dirname=tools_dirname,
    ) / _normalize_subdir(name)
