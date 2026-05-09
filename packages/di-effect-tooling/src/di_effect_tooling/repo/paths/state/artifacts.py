"""Repo artifacts path helpers.

Responsibility: Resolve artifacts paths under var/artifacts.
Usage: Call resolve_artifacts_dir/resolve_artifacts_subdir for artifacts paths.
Boundary: Path resolution only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.layout.dirnames import ARTIFACTS_DIRNAME
from di_effect_tooling.repo.layout.dirnames import VAR_DIRNAME
from di_effect_tooling.repo.paths.state.var import resolve_state_dir
from di_effect_tooling.repo.paths.state.var import resolve_state_subdir

# ============================================================================
# Public API
# ============================================================================


def resolve_artifacts_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    artifacts_dirname: str = ARTIFACTS_DIRNAME,
) -> Path:
    """Resolve the repo artifacts directory."""
    return resolve_state_dir(root, artifacts_dirname, var_dirname=var_dirname)


def resolve_artifacts_subdir(
    root: Path,
    name: str,
    *,
    var_dirname: str = VAR_DIRNAME,
    artifacts_dirname: str = ARTIFACTS_DIRNAME,
) -> Path:
    """Resolve a subdirectory under ``var/artifacts/``."""
    return resolve_state_subdir(
        root,
        artifacts_dirname,
        name,
        var_dirname=var_dirname,
    )
