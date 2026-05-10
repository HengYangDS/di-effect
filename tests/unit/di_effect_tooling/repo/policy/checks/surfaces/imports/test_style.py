"""Tests for import style scan helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.imports.style as module
from di_effect_stdlib.io.text import write_text

# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    write_text(path, content, encoding='utf-8', ensure_parent=True)
    return path


def _write_module(root: Path, package: str, module_name: str, content: str) -> Path:
    src_root = root / 'packages' / package / 'src'
    module_file = src_root.joinpath(*module_name.split('.')).with_suffix('.py')
    module_file.parent.mkdir(parents=True, exist_ok=True)
    package_parts = module_name.split('.')[:-1]
    for index in range(len(package_parts)):
        package_dir = src_root.joinpath(*package_parts[: index + 1])
        init_file = package_dir / '__init__.py'
        if not init_file.exists():
            write_text(init_file, '"""Boundary-only package."""\n', encoding='utf-8')
    write_text(module_file, content, encoding='utf-8')
    return module_file


def _repo_root() -> Path:
    """Return the repository root for real-module markdown examples."""
    for candidate in Path(__file__).resolve().parents:
        if (candidate / 'pyproject.toml').is_file():
            return candidate
    raise AssertionError('repository root not found')


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_python_package_root_child_module_imports(tmp_path: Path) -> None:
    _write_module(
        tmp_path,
        'di-effect-demo',
        'di_effect_demo.constants',
        '"""Concrete constants module."""\n',
    )
    source = _write(
        tmp_path / 'demo.py',
        'from di_effect_demo import constants\n',
    )

    issues = module.collect_import_style_issues(tmp_path, [source.as_posix()])

    assert issues == [
        'demo.py:1: module namespace imports must use `import di_effect_demo.constants as constants` instead of `from di_effect_demo import constants`'
    ]


def test_import_style_workers_use_dynamic_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('DI_EFFECT_IMPORT_STYLE_JOBS', '3')

    assert module._import_style_workers(1000) == 3  # noqa: SLF001


def test_import_style_workers_keep_small_scopes_serial(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv('DI_EFFECT_IMPORT_STYLE_JOBS', '8')

    assert module._import_style_workers(4) == 1  # noqa: SLF001


def test_collect_issues_flags_boundary_subpackage_child_module_imports(tmp_path: Path) -> None:
    _write_module(
        tmp_path,
        'di-effect-demo',
        'di_effect_demo.boundary.adapters',
        '"""Concrete boundary adapters module."""\n',
    )
    source = _write(
        tmp_path / 'demo.py',
        'from di_effect_demo.boundary import adapters as boundary_adapters\n',
    )

    issues = module.collect_import_style_issues(tmp_path, [source.as_posix()])

    assert issues == [
        'demo.py:1: module namespace imports must use `import di_effect_demo.boundary.adapters as boundary_adapters` instead of `from di_effect_demo.boundary import adapters as boundary_adapters`'
    ]


def test_collect_issues_flags_stdlib_module_bindings(tmp_path: Path) -> None:
    source = _write(
        tmp_path / 'demo.py',
        '\n'.join(
            [
                'from urllib import request as urllib_request',
                '_ = urllib_request.urlopen',
                '',
            ]
        ),
    )

    issues = module.collect_import_style_issues(tmp_path, [source.as_posix()])

    assert issues == [
        'demo.py:1: module namespace imports must use `import urllib.request as urllib_request` instead of `from urllib import request as urllib_request`'
    ]


def test_collect_issues_flags_only_module_bindings_in_mixed_from_import(tmp_path: Path) -> None:
    source = _write(
        tmp_path / 'demo.py',
        '\n'.join(
            [
                'from importlib import import_module, machinery as importlib_machinery',
                '_ = import_module',
                '_ = importlib_machinery.PathFinder',
                '',
            ]
        ),
    )

    issues = module.collect_import_style_issues(tmp_path, [source.as_posix()])

    assert issues == [
        'demo.py:1: module namespace imports must use `import importlib.machinery as importlib_machinery` instead of `from importlib import machinery as importlib_machinery`'
    ]


def test_collect_issues_allows_symbol_imports_and_relative_module_imports(tmp_path: Path) -> None:
    source = _write_module(
        tmp_path,
        'di-effect-demo',
        'di_effect_demo.runtime.main',
        '\n'.join(
            [
                '"""Runtime main module."""',
                'from . import helpers',
                'from di_effect_demo.subject import parse_row',
                '',
            ]
        ),
    )
    _write_module(
        tmp_path,
        'di-effect-demo',
        'di_effect_demo.runtime.helpers',
        '"""Sibling helper module."""\n',
    )
    _write_module(
        tmp_path,
        'di-effect-demo',
        'di_effect_demo.subject',
        '\n'.join(
            [
                '"""Concrete symbol module."""',
                '',
                'def parse_row() -> None:',
                '    return None',
                '',
            ]
        ),
    )

    issues = module.collect_import_style_issues(tmp_path, [source.as_posix()])

    assert issues == []


def test_collect_issues_flags_same_package_absolute_module_projection(tmp_path: Path) -> None:
    source = _write_module(
        tmp_path,
        'di-effect-demo',
        'di_effect_demo.runtime.main',
        '\n'.join(
            [
                '"""Runtime main module."""',
                'from di_effect_demo.runtime import helpers',
                '',
            ]
        ),
    )
    _write_module(
        tmp_path,
        'di-effect-demo',
        'di_effect_demo.runtime.helpers',
        '"""Sibling helper module."""\n',
    )

    issues = module.collect_import_style_issues(tmp_path, [source.as_posix()])

    assert issues == [
        'packages/di-effect-demo/src/di_effect_demo/runtime/main.py:2: module namespace imports '
        'must use `import di_effect_demo.runtime.helpers as helpers` instead of '
        '`from di_effect_demo.runtime import helpers`'
    ]


def test_collect_issues_allows_relative_subpackage_module_imports(tmp_path: Path) -> None:
    source = _write_module(
        tmp_path,
        'di-effect-demo',
        'di_effect_demo.runtime.main',
        '\n'.join(
            [
                '"""Runtime main module."""',
                'from .plugins import registry as registry_module',
                '',
            ]
        ),
    )
    _write_module(
        tmp_path,
        'di-effect-demo',
        'di_effect_demo.runtime.plugins.registry',
        '"""Plugin registry module."""\n',
    )

    issues = module.collect_import_style_issues(tmp_path, [source.as_posix()])

    assert issues == []


def test_scan_markdown_flags_top_level_package_child_module_imports() -> None:
    issues = module._scan_markdown(  # noqa: SLF001
        _repo_root(),
        'README.md',
        '\n'.join(
            [
                '```python',
                'from di_effect_core import constants',
                'from di_effect_core.markers import kinds',
                '```',
                '',
            ]
        ),
    )

    assert issues == [
        'README.md:2: module namespace imports must use `import di_effect_core.constants as constants` instead of `from di_effect_core import constants`',
        'README.md:3: module namespace imports must use `import di_effect_core.markers.kinds as kinds` instead of `from di_effect_core.markers import kinds`',
    ]


def test_scan_markdown_allows_negative_example_context() -> None:
    issues = module._scan_markdown(  # noqa: SLF001
        _repo_root(),
        'README.md',
        '\n'.join(
            [
                '```python',
                '# wrong: module namespaces must not use from-import projection',
                'from di_effect_core import constants',
                '```',
                '',
            ]
        ),
    )

    assert issues == []


def test_collect_issues_scans_extensionless_githook_entrypoints_for_module_style(
    tmp_path: Path,
) -> None:
    _write(
        tmp_path / '.githooks' / '_hook' / 'worktree' / 'primary.py',
        '"""Worktree hook module."""\n',
    )
    source = _write(
        tmp_path / '.githooks' / 'pre-commit',
        '#!/usr/bin/env python\nfrom _hook.worktree import primary as worktree_primary_module\n',
    )

    issues = module.collect_import_style_issues(tmp_path, [source.as_posix()])

    assert issues == [
        '.githooks/pre-commit:2: module namespace imports must use `import _hook.worktree.primary as worktree_primary_module` instead of `from _hook.worktree import primary as worktree_primary_module`'
    ]


def test_collect_issues_skips_missing_explicit_paths(tmp_path: Path) -> None:
    missing = (
        tmp_path
        / 'tests'
        / 'unit'
        / 'di_effect_tooling'
        / 'repo'
        / 'commands'
        / 'test_command_kernel_residual.py'
    )

    issues = module.collect_import_style_issues(tmp_path, [missing.as_posix()])

    assert issues == []
