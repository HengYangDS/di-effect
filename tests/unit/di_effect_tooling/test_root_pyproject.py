"""Tests for di_effect_tooling.repo.root_pyproject."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_stdlib.config.loaders.files import write_toml_mapping
from di_effect_tooling.repo.root_pyproject import find_repo_pyproject_mapping
from di_effect_tooling.repo.root_pyproject import find_repo_pyproject_value
from di_effect_tooling.repo.root_pyproject import load_repo_pyproject
from di_effect_tooling.repo.root_pyproject import require_repo_pyproject_mapping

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
<<<<<<< HEAD
    assert find_repo_pyproject_mapping(
        tmp_path,
        path=('tool', 'di_effect', 'python', 'default'),
    ) is None
||||||| a4a8a6a8c
=======
    assert (
        find_repo_pyproject_mapping(
            tmp_path,
            path=('tool', 'di_effect', 'python', 'default'),
        )
        is None
    )
>>>>>>> dev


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
