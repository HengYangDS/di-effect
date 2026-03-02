"""Repo artifacts path helpers.

Responsibility: Resolve artifacts paths under var/artifacts.
Usage: Call resolve_artifacts_dir/resolve_artifacts_subdir for artifacts paths.
Boundary: Path resolution only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.layout import ARTIFACTS_DIRNAME
from di_effect_tooling.repo.layout import VAR_DIRNAME
from di_effect_tooling.repo.paths._shared import _normalize_subdir
from di_effect_tooling.repo.paths.var import resolve_var_subdir

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resolve_artifacts_dir',
    'resolve_artifacts_subdir',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_artifacts_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    artifacts_dirname: str = ARTIFACTS_DIRNAME,
) -> Path:
    """Resolve the repo artifacts directory.

    Args:
        root (Path): Repository root.
        var_dirname (str): Var directory name override.
        artifacts_dirname (str): Artifacts directory name override.

    Returns:
        Path: Resolved artifacts directory path.
    """
    return resolve_var_subdir(root, artifacts_dirname, var_dirname=var_dirname)


def resolve_artifacts_subdir(
    root: Path,
    name: str,
    *,
    var_dirname: str = VAR_DIRNAME,
    artifacts_dirname: str = ARTIFACTS_DIRNAME,
) -> Path:
    """Resolve a subdirectory under var/artifacts/.

    Args:
        root (Path): Repository root.
        name (str): Artifacts subdirectory name.
        var_dirname (str): Var directory name override.
        artifacts_dirname (str): Artifacts directory name override.

    Returns:
        Path: Resolved artifacts subdirectory path.
    """
    return resolve_artifacts_dir(
        root,
        var_dirname=var_dirname,
        artifacts_dirname=artifacts_dirname,
    ) / _normalize_subdir(name)
