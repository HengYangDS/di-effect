"""Tests for di_effect_tooling.repo.tool_stack.sync.lists."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.tool_stack.sync.lists as sync_tooling_lists
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.packaging.pyproject_io import load_pyproject
from tests._namespace import TestNamespace
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _seed_repo(tmp_path: Path) -> None:
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {
            'tool': {
                'di_effect': {
                    'python': {
                        'ruff': '3.12',
                        'mypy': '3.12',
                        'ty': '3.12',
                    }
                },
                'pytest': {
                    'ini_options': {
                        'addopts': '-q\n--cov=retired\n--cov-branch\n',
                    }
                },
                'coverage': {
                    'run': {'source': ['retired']},
                },
                'mypy': {
                    'python_version': '3.12',
                    'files': ['packages/retired/src'],
                },
                'ty': {
                    'environment': {
                        'python-version': '3.8',
                        'extra-paths': ['./packages/retired/src'],
                    }
                },
                'ruff': {
                    'target-version': 'py37',
                    'lint': {'isort': {'known-first-party': ['retired']}},
                },
            }
        },
    )
    for package_name in ('di-effect-zeta', 'di-effect-alpha'):
        package_dir = tmp_path / 'packages' / package_name
        package_dir.mkdir(parents=True, exist_ok=True)
        (package_dir / 'src').mkdir(parents=True, exist_ok=True)
        module_dir = package_dir / 'src' / package_name.replace('-', '_')
        module_dir.mkdir(parents=True, exist_ok=True)
        (module_dir / '__init__.py').write_text('VALUE = 1\n', encoding='utf-8')
        write_toml_mapping(
            package_dir / 'pyproject.toml',
            {'project': {'name': package_name}},
        )
    rust_only_dir = tmp_path / 'packages' / 'di-effect-rusty'
    rust_only_dir.mkdir(parents=True, exist_ok=True)
    (rust_only_dir / 'src').mkdir(parents=True, exist_ok=True)
    (rust_only_dir / 'src' / 'lib.rs').write_text('pub fn ready() {}\n', encoding='utf-8')
    write_toml_mapping(
        rust_only_dir / 'pyproject.toml',
        {'project': {'name': 'di-effect-rusty'}},
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_updates_tool_targets_from_python_policy(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _seed_repo(tmp_path)
    monkeypatch.setattr(sync_tooling_lists, 'repo_root', lambda: tmp_path)
    code = sync_tooling_lists._run(TestNamespace(check=False))  # noqa: SLF001
    assert code == 0

    data = load_pyproject(tmp_path / 'pyproject.toml')
    tool = data['tool']
    assert tool['coverage']['run']['source'] == [
        'di_effect_alpha',
        'di_effect_rusty',
        'di_effect_zeta',
    ]
    assert tool['mypy']['python_version'] == '3.12'
    assert tool['mypy']['files'] == [
        'packages/di-effect-alpha/src',
        'packages/di-effect-rusty/src',
        'packages/di-effect-zeta/src',
    ]
    assert tool['ty']['environment']['python-version'] == '3.12'
    assert tool['ty']['environment']['extra-paths'] == ['./packages/retired/src']
    assert tool['ruff']['target-version'] == 'py312'
    assert tool['ruff']['lint']['isort']['known-first-party'] == [
        'di_effect_alpha',
        'di_effect_rusty',
        'di_effect_zeta',
    ]


def test_run_check_detects_mypy_files_drift(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _seed_repo(tmp_path)
    monkeypatch.setattr(sync_tooling_lists, 'repo_root', lambda: tmp_path)
    assert sync_tooling_lists._run(TestNamespace(check=False)) == 0  # noqa: SLF001

    pyproject_path = tmp_path / 'pyproject.toml'
    content = read_text(pyproject_path, encoding='utf-8')
    content = content.replace(
        '"packages/di-effect-alpha/src",',
        '"packages/retired/src",',
        1,
    )
    write_toml_mapping_text_file(pyproject_path, content)

    assert sync_tooling_lists._run(TestNamespace(check=True)) == 1  # noqa: SLF001


def test_run_check_passes_when_up_to_date(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _seed_repo(tmp_path)
    monkeypatch.setattr(sync_tooling_lists, 'repo_root', lambda: tmp_path)
    assert sync_tooling_lists._run(TestNamespace(check=False)) == 0  # noqa: SLF001
    assert sync_tooling_lists._run(TestNamespace(check=True)) == 0  # noqa: SLF001


def test_run_check_detects_python_target_drift(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _seed_repo(tmp_path)
    monkeypatch.setattr(sync_tooling_lists, 'repo_root', lambda: tmp_path)
    assert sync_tooling_lists._run(TestNamespace(check=False)) == 0  # noqa: SLF001

    pyproject_path = tmp_path / 'pyproject.toml'
    content = read_text(pyproject_path, encoding='utf-8')
    content = content.replace('target-version = "py312"', 'target-version = "py37"', 1)
    write_toml_mapping_text_file(pyproject_path, content)

    assert sync_tooling_lists._run(TestNamespace(check=True)) == 1  # noqa: SLF001


def test_iter_packages_uses_canonical_package_name_for_directory_alias(tmp_path: Path) -> None:
    package_dir = tmp_path / 'packages' / 'alias-local'
    package_dir.mkdir(parents=True, exist_ok=True)
    (package_dir / 'src').mkdir(parents=True, exist_ok=True)
    write_toml_mapping_text_file(
        package_dir / 'pyproject.toml',
        '[project]\nname = "di-effect-example"\nversion = "0.1.0"\n',
    )

    assert list(sync_tooling_lists._iter_packages(tmp_path)) == [  # noqa: SLF001
        ('di-effect-example', 'di_effect_example', 'packages/alias-local/src')
    ]


def test_mypy_file_targets_use_tracked_package_src_paths() -> None:
    packages = [
        ('di-effect-core', 'di_effect_core', 'packages/di-effect-core/src'),
        ('di-effect-tooling', 'di_effect_tooling', 'packages/di-effect-tooling/src'),
    ]

    assert sync_tooling_lists._mypy_file_targets(packages) == [  # noqa: SLF001
        'packages/di-effect-core/src',
        'packages/di-effect-tooling/src',
    ]


def test_run_requires_python_policy_keys(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _seed_repo(tmp_path)
    pyproject_path = tmp_path / 'pyproject.toml'
    content = read_text(pyproject_path, encoding='utf-8').replace('ruff = "3.12"\n', '', 1)
    write_toml_mapping_text_file(pyproject_path, content)
    monkeypatch.setattr(sync_tooling_lists, 'repo_root', lambda: tmp_path)

    with pytest.raises(ValueError, match='tool.di_effect.python.ruff is required'):
        sync_tooling_lists._run(TestNamespace(check=False))  # noqa: SLF001
