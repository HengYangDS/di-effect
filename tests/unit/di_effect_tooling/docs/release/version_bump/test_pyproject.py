"""Tests for release version-bump pyproject helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.release.version_bump.pyproject as module
from di_effect_stdlib.io.text import read_text
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_write_project_version_uses_shared_text_helper(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pyproject_path = tmp_path / 'pyproject.toml'
    write_toml_text_file(
        pyproject_path,
        '[project]\nname = "demo"\nversion = "0.1.0"\n',
    )
    captured = {}

    def _fake_write_text_path(path: object, content: object, **kwargs: object) -> object:  # noqa: ANN001
        captured['path'] = path
        captured['content'] = content
        captured['kwargs'] = kwargs
        write_toml_text_file(path, content)
        return path

    monkeypatch.setattr(module, 'write_text_path', _fake_write_text_path)

    module.write_project_version(pyproject_path, version='0.2.0')

    assert captured == {
        'path': pyproject_path,
        'content': '[project]\nname = "demo"\nversion = "0.2.0"\n',
        'kwargs': {'encoding': 'utf-8', 'newline': '\n'},
    }
    assert read_text(pyproject_path, encoding='utf-8') == captured['content']
