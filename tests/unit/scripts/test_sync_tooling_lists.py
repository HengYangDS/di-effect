"""Tests for scripts.sync.sync_tooling_lists."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from scripts.sync import sync_tooling_lists

# ============================================================================
# Helpers
# ============================================================================


def _seed_repo(tmp_path: Path) -> None:
    pyproject = """[tool.di_effect.python]
ruff = "3.11"
mypy = "3.9"
ty = "3.10"

[tool.pytest.ini_options]
addopts = \"\"\"-q
--cov=legacy
--cov-branch
\"\"\"

[tool.coverage.run]
source = [\"legacy\"]

[tool.mypy]
python_version = "3.6"
files = [\"packages/legacy/src\"]

[tool.ty.environment]
python-version = "3.8"
extra-paths = [\"./packages/legacy/src\"]

[tool.ruff]
target-version = "py37"

[tool.ruff.lint.isort]
known-first-party = [\"legacy\"]
"""
    write_text(tmp_path / 'pyproject.toml', pyproject, encoding='utf-8')
    for package_name in ('di-effect-zeta', 'di-effect-alpha'):
        package_dir = tmp_path / 'packages' / package_name
        package_dir.mkdir(parents=True, exist_ok=True)
        (package_dir / 'src').mkdir(parents=True, exist_ok=True)
        write_text(
            package_dir / 'pyproject.toml',
            f'[project]\nname = "{package_name}"\n',
            encoding='utf-8',
        )


# ============================================================================
# Tests
# ============================================================================


def test_run_updates_ty_extra_paths(monkeypatch, tmp_path):
    _seed_repo(tmp_path)
    monkeypatch.setattr(sync_tooling_lists, 'repo_root', lambda: tmp_path)
    code = sync_tooling_lists._run(SimpleNamespace(check=False))  # noqa: SLF001
    assert code == 0

    data = load_pyproject(tmp_path / 'pyproject.toml')
    tool = data['tool']
    assert tool['coverage']['run']['source'] == ['di_effect_alpha', 'di_effect_zeta']
    assert tool['mypy']['python_version'] == '3.9'
    assert tool['mypy']['files'] == ['packages/di-effect-alpha/src', 'packages/di-effect-zeta/src']
    assert tool['ty']['environment']['python-version'] == '3.10'
    assert tool['ty']['environment']['extra-paths'] == [
        './packages/di-effect-alpha/src',
        './packages/di-effect-zeta/src',
    ]
    assert tool['ruff']['target-version'] == 'py311'
    assert tool['ruff']['lint']['isort']['known-first-party'] == [
        'di_effect_alpha',
        'di_effect_zeta',
    ]


def test_run_check_detects_ty_extra_paths_drift(monkeypatch, tmp_path):
    _seed_repo(tmp_path)
    monkeypatch.setattr(sync_tooling_lists, 'repo_root', lambda: tmp_path)
    assert sync_tooling_lists._run(SimpleNamespace(check=False)) == 0  # noqa: SLF001

    pyproject_path = tmp_path / 'pyproject.toml'
    content = read_text(pyproject_path, encoding='utf-8')
    content = content.replace(
        './packages/di-effect-alpha/src',
        './packages/legacy/src',
        1,
    )
    write_text(pyproject_path, content, encoding='utf-8')

    assert sync_tooling_lists._run(SimpleNamespace(check=True)) == 1  # noqa: SLF001


def test_run_check_passes_when_up_to_date(monkeypatch, tmp_path):
    _seed_repo(tmp_path)
    monkeypatch.setattr(sync_tooling_lists, 'repo_root', lambda: tmp_path)
    assert sync_tooling_lists._run(SimpleNamespace(check=False)) == 0  # noqa: SLF001
    assert sync_tooling_lists._run(SimpleNamespace(check=True)) == 0  # noqa: SLF001


def test_run_check_detects_python_target_drift(monkeypatch, tmp_path):
    _seed_repo(tmp_path)
    monkeypatch.setattr(sync_tooling_lists, 'repo_root', lambda: tmp_path)
    assert sync_tooling_lists._run(SimpleNamespace(check=False)) == 0  # noqa: SLF001

    pyproject_path = tmp_path / 'pyproject.toml'
    content = read_text(pyproject_path, encoding='utf-8')
    content = content.replace('target-version = "py311"', 'target-version = "py37"', 1)
    write_text(pyproject_path, content, encoding='utf-8')

    assert sync_tooling_lists._run(SimpleNamespace(check=True)) == 1  # noqa: SLF001
