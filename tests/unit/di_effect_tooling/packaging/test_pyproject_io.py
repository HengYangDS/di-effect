"""Tests for di_effect_tooling.packaging.pyproject_io."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_tooling.packaging.pyproject_io import load_project_table
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_load_project_table_requires_project_by_default(tmp_path: Path) -> None:
    path = tmp_path / 'pyproject.toml'
    write_toml_mapping_text_file(path, '[tool.sample]\nname = "x"\n')
    with pytest.raises(ValueError, match='missing \\[project\\] table'):
        load_project_table(path)


def test_load_project_table_can_skip_missing_project(tmp_path: Path) -> None:
    path = tmp_path / 'pyproject.toml'
    write_toml_mapping_text_file(path, '[tool.sample]\nname = "x"\n')
    assert load_project_table(path, required=False) is None


def test_load_project_table_rejects_non_table_project(tmp_path: Path) -> None:
    path = tmp_path / 'pyproject.toml'
    write_toml_mapping_text_file(path, 'project = "x"\n')
    with pytest.raises(ValueError, match='\\[project\\] must be a table'):
        load_project_table(path)
