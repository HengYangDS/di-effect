"""Repo tools state path helpers.

Responsibility: Resolve tool state paths under var/tools.
Usage: Call resolve_tools_state_dir/resolve_tools_state_subdir for tool state paths.
Boundary: Path resolution only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.layout.dirnames import TOOLS_STATE_DIRNAME
from di_effect_tooling.repo.layout.dirnames import VAR_DIRNAME
from di_effect_tooling.repo.paths.state.var import resolve_state_dir
from di_effect_tooling.repo.paths.state.var import resolve_state_subdir

# ============================================================================
# Public API
# ============================================================================


def resolve_tools_state_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    tools_dirname: str = TOOLS_STATE_DIRNAME,
) -> Path:
    """Resolve the repo tools state directory under ``var/``."""
    return resolve_state_dir(root, tools_dirname, var_dirname=var_dirname)


def resolve_tools_state_subdir(
    root: Path,
    name: str,
    *,
    var_dirname: str = VAR_DIRNAME,
    tools_dirname: str = TOOLS_STATE_DIRNAME,
) -> Path:
    """Resolve a subdirectory under ``var/tools/``."""
    return resolve_state_subdir(
        root,
        tools_dirname,
        name,
        var_dirname=var_dirname,
    )
