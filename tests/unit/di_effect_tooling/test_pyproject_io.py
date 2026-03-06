"""Tests for di_effect_tooling.packaging.pyproject_io."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_tooling.packaging.pyproject_io import load_project_table

# ============================================================================
# Tests
# ============================================================================


def test_load_project_table_requires_project_by_default(tmp_path: Path):
    path = tmp_path / 'pyproject.toml'
    path.write_text('[tool.sample]\nname = "x"\n', encoding='utf-8')
    with pytest.raises(ValueError, match='missing \\[project\\] table'):
        load_project_table(path)


def test_load_project_table_can_skip_missing_project(tmp_path: Path):
    path = tmp_path / 'pyproject.toml'
    path.write_text('[tool.sample]\nname = "x"\n', encoding='utf-8')
    assert load_project_table(path, required=False) is None


def test_load_project_table_rejects_non_table_project(tmp_path: Path):
    path = tmp_path / 'pyproject.toml'
    path.write_text('project = "x"\n', encoding='utf-8')
    with pytest.raises(ValueError, match='\\[project\\] must be a table'):
        load_project_table(path)
