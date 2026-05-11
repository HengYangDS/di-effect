"""Tests for di_effect_tooling.repo.paths.state helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_tooling.repo.paths.state.artifacts import resolve_artifacts_dir
from di_effect_tooling.repo.paths.state.artifacts import resolve_artifacts_subdir
from di_effect_tooling.repo.paths.state.cache import cache_file_path
from di_effect_tooling.repo.paths.state.cache import resolve_cache_dir
from di_effect_tooling.repo.paths.state.cache import resolve_hypothesis_dir
from di_effect_tooling.repo.paths.state.cache import resolve_pycache_dir
from di_effect_tooling.repo.paths.state.directories import resolve_benchmarks_dir
from di_effect_tooling.repo.paths.state.directories import resolve_config_dir
from di_effect_tooling.repo.paths.state.directories import resolve_data_dir
from di_effect_tooling.repo.paths.state.directories import resolve_evidence_dir
from di_effect_tooling.repo.paths.state.directories import resolve_plugins_dir
from di_effect_tooling.repo.paths.state.directories import resolve_reports_dir
from di_effect_tooling.repo.paths.state.directories import resolve_tmp_dir
from di_effect_tooling.repo.paths.state.tools import resolve_tools_state_dir
from di_effect_tooling.repo.paths.state.tools import resolve_tools_state_subdir
from di_effect_tooling.repo.paths.state.var import resolve_nested_state_dir
from di_effect_tooling.repo.paths.state.var import resolve_state_dir
from di_effect_tooling.repo.paths.state.var import resolve_state_subdir
from di_effect_tooling.repo.paths.state.var import resolve_var_dir
from di_effect_tooling.repo.paths.state.var import resolve_var_subdir
from di_effect_tooling.repo.paths.state.var import var_file_path
from di_effect_tooling.repo.paths.state.venv import resolve_venv_path
from di_effect_tooling.repo.paths.state.venv import resolve_venv_root

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize(
    ('resolver', 'expected'),
    [
        (resolve_var_dir, Path('var')),
        (resolve_cache_dir, Path('var/cache')),
        (resolve_artifacts_dir, Path('var/artifacts')),
        (resolve_tools_state_dir, Path('var/tools')),
        (resolve_venv_root, Path('var/venvs')),
        (resolve_benchmarks_dir, Path('var/benchmarks')),
        (resolve_config_dir, Path('var/config')),
        (resolve_data_dir, Path('var/data')),
        (resolve_evidence_dir, Path('var/evidence')),
        (resolve_plugins_dir, Path('var/plugins')),
        (resolve_reports_dir, Path('var/reports')),
        (resolve_tmp_dir, Path('var/tmp')),
    ],
)
def test_state_dir_resolvers_share_var_root(
    tmp_path: Path, resolver: object, expected: Path
) -> None:
    assert resolver(tmp_path) == tmp_path / expected


@pytest.mark.parametrize(
    ('resolver', 'name', 'expected'),
    [
        (resolve_var_subdir, ' /reports/ ', Path('var/reports')),
        (resolve_artifacts_subdir, ' /diagrams/ ', Path('var/artifacts/diagrams')),
        (resolve_tools_state_subdir, r'\\likec4\\', Path('var/tools/likec4')),
        (resolve_venv_path, ' /unit/ ', Path('var/venvs/unit')),
    ],
)
def test_state_subdir_resolvers_normalize_names(
    tmp_path: Path,
    resolver: object,
    name: str,
    expected: Path,
) -> None:
    assert resolver(tmp_path, name) == tmp_path / expected


def test_state_dir_helpers_extend_var_resolution(tmp_path: Path) -> None:
    assert resolve_state_dir(tmp_path, ' reports ') == tmp_path / 'var' / 'reports'
    assert (
        resolve_state_subdir(tmp_path, 'reports', ' daily ')
        == tmp_path / 'var' / 'reports' / 'daily'
    )
    assert (
        resolve_nested_state_dir(tmp_path, 'cache', 'pycache', 'unit')
        == tmp_path / 'var' / 'cache' / 'pycache' / 'unit'
    )


def test_cache_nested_paths_reuse_the_same_state_dir_helpers(tmp_path: Path) -> None:
    assert resolve_pycache_dir(tmp_path) == tmp_path / 'var' / 'cache' / 'pycache'
    assert resolve_hypothesis_dir(tmp_path) == tmp_path / 'var' / 'cache' / 'hypothesis'


def test_file_helpers_support_relative_and_rooted_paths(tmp_path: Path) -> None:
    assert var_file_path('report.json', 'reports') == Path('var/reports/report.json')
    assert (
        var_file_path('report.json', 'reports', root=tmp_path)
        == tmp_path / 'var' / 'reports' / 'report.json'
    )
    assert cache_file_path('state.json') == Path('var/cache/state.json')
    assert cache_file_path('state.json', root=tmp_path) == tmp_path / 'var' / 'cache' / 'state.json'


def test_state_dir_resolvers_preserve_blank_dirname_validation(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match='Subdirectory name must not be empty'):
        resolve_artifacts_dir(tmp_path, artifacts_dirname='   ')
