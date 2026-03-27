"""Extra coverage tests for di_effect_tooling.packaging.pyproject_io."""

from pathlib import Path

import pytest

from di_effect_tooling.packaging.pyproject_io import load_project_table
from di_effect_tooling.packaging.pyproject_io import load_pyproject


class TestLoadPyprojectError:
    def test_invalid_toml_raises(self, tmp_path: Path) -> None:
        f = tmp_path / 'pyproject.toml'
        f.write_text('[[[[invalid', encoding='utf-8')
        with pytest.raises(ValueError, match='pyproject.toml'):
            load_pyproject(f)


class TestLoadProjectTable:
    def test_missing_project_optional(self, tmp_path: Path) -> None:
        f = tmp_path / 'pyproject.toml'
        f.write_text('[build-system]\nrequires = []\n', encoding='utf-8')
        assert load_project_table(f, required=False) is None

    def test_project_not_dict_optional(self, tmp_path: Path) -> None:
        f = tmp_path / 'pyproject.toml'
        f.write_text('project = "not a table"\n', encoding='utf-8')
        assert load_project_table(f, required=False) is None

    def test_project_not_dict_required(self, tmp_path: Path) -> None:
        f = tmp_path / 'pyproject.toml'
        f.write_text('project = "not a table"\n', encoding='utf-8')
        with pytest.raises(ValueError, match='must be a table'):
            load_project_table(f, required=True)
