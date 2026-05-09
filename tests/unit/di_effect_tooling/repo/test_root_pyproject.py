"""Tests for di_effect_tooling.repo.config.pyproject."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_tooling.repo.config.pyproject import collect_pyproject_str_tuple
from di_effect_tooling.repo.config.pyproject import find_repo_pyproject_mapping
from di_effect_tooling.repo.config.pyproject import find_repo_pyproject_value
from di_effect_tooling.repo.config.pyproject import load_repo_pyproject
from di_effect_tooling.repo.config.pyproject import require_pyproject_mapping_value
from di_effect_tooling.repo.config.pyproject import require_pyproject_str_tuple
from di_effect_tooling.repo.config.pyproject import require_repo_pyproject_mapping
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Tests
# ============================================================================


def test_load_repo_pyproject_reads_root_file(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {'tool': {'di_effect': {'python': {'default': '3.12'}}}},
    )

    data = load_repo_pyproject(tmp_path)

    assert data['tool'] == {'di_effect': {'python': {'default': '3.12'}}}


def test_find_repo_pyproject_value_returns_none_when_file_is_missing(tmp_path: Path) -> None:
    assert find_repo_pyproject_value(tmp_path, path=('tool', 'di_effect')) is None


def test_find_repo_pyproject_mapping_returns_only_mappings(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {'tool': {'di_effect': {'python': {'default': '3.12'}}}},
    )

    assert find_repo_pyproject_mapping(tmp_path, path=('tool', 'di_effect', 'python')) == {
        'default': '3.12'
    }
    assert (
        find_repo_pyproject_mapping(
            tmp_path,
            path=('tool', 'di_effect', 'python', 'default'),
        )
        is None
    )


def test_require_repo_pyproject_mapping_rejects_non_mapping_values(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {'tool': {'di_effect': {'python': {'default': '3.12'}}}},
    )

    with pytest.raises(TypeError, match='python config is invalid'):
        require_repo_pyproject_mapping(
            tmp_path,
            path=('tool', 'di_effect', 'python', 'default'),
            message='python config is invalid',
        )


def test_require_pyproject_mapping_value_rejects_non_mapping_values() -> None:
    with pytest.raises(TypeError, match='mapping is invalid'):
        require_pyproject_mapping_value([], message='mapping is invalid')


def test_require_pyproject_str_tuple_rejects_non_string_items() -> None:
    with pytest.raises(TypeError, match='list is invalid'):
        require_pyproject_str_tuple(['ok', 1], message='list is invalid')


def test_require_pyproject_str_tuple_can_strip_and_drop_empty() -> None:
    assert require_pyproject_str_tuple(
        [' alpha ', '', '  ', 'beta'],
        message='list is invalid',
        strip=True,
        drop_empty=True,
    ) == ('alpha', 'beta')


def test_collect_pyproject_str_tuple_ignores_invalid_shapes() -> None:
    assert collect_pyproject_str_tuple('bad') == ()
    assert collect_pyproject_str_tuple(['alpha', 1, 'beta']) == ('alpha', 'beta')


def test_repo_root_pyproject_disables_uv_managed_project_mode() -> None:
    tool_uv = find_repo_pyproject_mapping(repo_root(), path=('tool', 'uv'))

    assert tool_uv is not None
    assert tool_uv.get('package') is False
    assert tool_uv.get('managed') is False
