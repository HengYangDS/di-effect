"""Repo var directory helpers for common subdirectories.

Responsibility: Resolve standard var/ subdirectories (reports, data, etc.).
Usage: Call resolve_*_dir helpers for common repo subdirectories.
Boundary: Path resolution only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.layout import BENCHMARKS_DIRNAME
from di_effect_tooling.repo.layout import CONFIG_DIRNAME
from di_effect_tooling.repo.layout import DATA_DIRNAME
from di_effect_tooling.repo.layout import EVIDENCE_DIRNAME
from di_effect_tooling.repo.layout import PLUGINS_DIRNAME
from di_effect_tooling.repo.layout import REPORTS_DIRNAME
from di_effect_tooling.repo.layout import TMP_DIRNAME
from di_effect_tooling.repo.layout import VAR_DIRNAME
from di_effect_tooling.repo.paths.var import resolve_var_subdir

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resolve_benchmarks_dir',
    'resolve_config_dir',
    'resolve_data_dir',
    'resolve_evidence_dir',
    'resolve_plugins_dir',
    'resolve_reports_dir',
    'resolve_tmp_dir',
]

# ============================================================================
# Public API
# ============================================================================


def resolve_benchmarks_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    benchmarks_dirname: str = BENCHMARKS_DIRNAME,
) -> Path:
    """Resolve the repo benchmarks directory.

    Args:
        root (Path): Repository root.
        var_dirname (str): Var directory name override.
        benchmarks_dirname (str): Benchmarks directory name override.

    Returns:
        Path: Resolved benchmarks directory path.
    """
    return resolve_var_subdir(root, benchmarks_dirname, var_dirname=var_dirname)


def resolve_config_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    config_dirname: str = CONFIG_DIRNAME,
) -> Path:
    """Resolve the repo config directory.

    Args:
        root (Path): Repository root.
        var_dirname (str): Var directory name override.
        config_dirname (str): Config directory name override.

    Returns:
        Path: Resolved config directory path.
    """
    return resolve_var_subdir(root, config_dirname, var_dirname=var_dirname)


def resolve_data_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    data_dirname: str = DATA_DIRNAME,
) -> Path:
    """Resolve the repo data directory.

    Args:
        root (Path): Repository root.
        var_dirname (str): Var directory name override.
        data_dirname (str): Data directory name override.

    Returns:
        Path: Resolved data directory path.
    """
    return resolve_var_subdir(root, data_dirname, var_dirname=var_dirname)


def resolve_evidence_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    evidence_dirname: str = EVIDENCE_DIRNAME,
) -> Path:
    """Resolve the repo evidence directory.

    Args:
        root (Path): Repository root.
        var_dirname (str): Var directory name override.
        evidence_dirname (str): Evidence directory name override.

    Returns:
        Path: Resolved evidence directory path.
    """
    return resolve_var_subdir(root, evidence_dirname, var_dirname=var_dirname)


def resolve_plugins_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    plugins_dirname: str = PLUGINS_DIRNAME,
) -> Path:
    """Resolve the repo plugins directory.

    Args:
        root (Path): Repository root.
        var_dirname (str): Var directory name override.
        plugins_dirname (str): Plugins directory name override.

    Returns:
        Path: Resolved plugins directory path.
    """
    return resolve_var_subdir(root, plugins_dirname, var_dirname=var_dirname)


def resolve_reports_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    reports_dirname: str = REPORTS_DIRNAME,
) -> Path:
    """Resolve the repo reports directory.

    Args:
        root (Path): Repository root.
        var_dirname (str): Var directory name override.
        reports_dirname (str): Reports directory name override.

    Returns:
        Path: Resolved reports directory path.
    """
    return resolve_var_subdir(root, reports_dirname, var_dirname=var_dirname)


def resolve_tmp_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    tmp_dirname: str = TMP_DIRNAME,
) -> Path:
    """Resolve the repo tmp directory.

    Args:
        root (Path): Repository root.
        var_dirname (str): Var directory name override.
        tmp_dirname (str): Tmp directory name override.

    Returns:
        Path: Resolved tmp directory path.
    """
    return resolve_var_subdir(root, tmp_dirname, var_dirname=var_dirname)
