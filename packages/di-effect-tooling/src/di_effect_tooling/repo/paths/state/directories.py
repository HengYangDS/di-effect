"""Repo var directory helpers for common subdirectories.

Responsibility: Resolve standard var/ subdirectories (reports, data, etc.).
Usage: Call resolve_*_dir helpers for common repo subdirectories.
Boundary: Path resolution only; no filesystem mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.layout.dirnames import BENCHMARKS_DIRNAME
from di_effect_tooling.repo.layout.dirnames import DATA_DIRNAME
from di_effect_tooling.repo.layout.dirnames import EVIDENCE_DIRNAME
from di_effect_tooling.repo.layout.dirnames import REPORTS_DIRNAME
from di_effect_tooling.repo.layout.dirnames import TMP_DIRNAME
from di_effect_tooling.repo.layout.dirnames import VAR_DIRNAME
from di_effect_tooling.repo.layout.workspace import CONFIG_DIRNAME
from di_effect_tooling.repo.layout.workspace import PLUGINS_DIRNAME
from di_effect_tooling.repo.paths.state.var import resolve_state_dir

# ============================================================================
# Public API
# ============================================================================


def resolve_benchmarks_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    benchmarks_dirname: str = BENCHMARKS_DIRNAME,
) -> Path:
    """Resolve the repo benchmarks directory."""
    return resolve_state_dir(root, benchmarks_dirname, var_dirname=var_dirname)


def resolve_config_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    config_dirname: str = CONFIG_DIRNAME,
) -> Path:
    """Resolve the repo config directory."""
    return resolve_state_dir(root, config_dirname, var_dirname=var_dirname)


def resolve_data_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    data_dirname: str = DATA_DIRNAME,
) -> Path:
    """Resolve the repo data directory."""
    return resolve_state_dir(root, data_dirname, var_dirname=var_dirname)


def resolve_evidence_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    evidence_dirname: str = EVIDENCE_DIRNAME,
) -> Path:
    """Resolve the repo evidence directory."""
    return resolve_state_dir(root, evidence_dirname, var_dirname=var_dirname)


def resolve_plugins_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    plugins_dirname: str = PLUGINS_DIRNAME,
) -> Path:
    """Resolve the repo plugins directory."""
    return resolve_state_dir(root, plugins_dirname, var_dirname=var_dirname)


def resolve_reports_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    reports_dirname: str = REPORTS_DIRNAME,
) -> Path:
    """Resolve the repo reports directory."""
    return resolve_state_dir(root, reports_dirname, var_dirname=var_dirname)


def resolve_tmp_dir(
    root: Path,
    *,
    var_dirname: str = VAR_DIRNAME,
    tmp_dirname: str = TMP_DIRNAME,
) -> Path:
    """Resolve the repo tmp directory."""
    return resolve_state_dir(root, tmp_dirname, var_dirname=var_dirname)
