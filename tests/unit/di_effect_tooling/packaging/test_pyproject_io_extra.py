"""Extra coverage tests for di_effect_tooling.packaging.pyproject_io."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_tooling.packaging.pyproject_io import load_project_table
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


class TestLoadPyprojectError:
    def test_invalid_toml_raises(self, tmp_path: Path) -> None:
        f = tmp_path / 'pyproject.toml'
        # Intentionally invalid TOML: allow_direct_toml_write
        f.write_text('[[[[invalid', encoding='utf-8')
        with pytest.raises(ValueError, match='pyproject.toml'):
            load_pyproject(f)


class TestLoadProjectTable:
    def test_missing_project_optional(self, tmp_path: Path) -> None:
        f = tmp_path / 'pyproject.toml'
        write_toml_mapping_text_file(f, '[build-system]\nrequires = []\n')
        assert load_project_table(f, required=False) is None

    def test_project_not_dict_optional(self, tmp_path: Path) -> None:
        f = tmp_path / 'pyproject.toml'
        write_toml_mapping_text_file(f, 'project = "not a table"\n')
        assert load_project_table(f, required=False) is None

    def test_project_not_dict_required(self, tmp_path: Path) -> None:
        f = tmp_path / 'pyproject.toml'
        write_toml_mapping_text_file(f, 'project = "not a table"\n')
        with pytest.raises(ValueError, match='must be a table'):
            load_project_table(f, required=True)
