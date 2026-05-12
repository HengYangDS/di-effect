"""Tests for di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.public_private_alias."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.public_private_alias as module
from tests._factories import write_text_fixture

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_public_private_alias_boundary(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        '\n'.join(
            [
                'def _helper() -> int:',
                '    return 1',
                '',
                'helper = _helper',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/demo/src/demo.py:4: define helper directly instead of aliasing _helper'
    ]


def test_collect_issues_flags_private_source_assignment_alias(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        'exported = _different_name\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/demo/src/demo.py:1: avoid aliasing private name _different_name as exported; define '
        'exported directly or rename the source symbol'
    ]


def test_collect_issues_flags_private_local_assignment_alias(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        '_scan_roots = SCAN_ROOTS\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/demo/src/demo.py:1: avoid aliasing public name SCAN_ROOTS as _scan_roots; use the '
        'source symbol directly or keep a descriptive non-private name'
    ]


def test_collect_issues_flags_main_import_alias_shell_in_executable_surface(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        '\n'.join(
            [
                'from di_effect_tooling.repo.commands.runtime import run_demo as main',
                '',
                "if __name__ == '__main__':",
                '    main()',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/demo/src/demo.py:1: do not alias imported callables to main in executable surfaces; '
        'import the canonical callable directly'
    ]


def test_collect_issues_flags_main_assignment_alias_shell_in_executable_surface(
    tmp_path: Path,
) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        '\n'.join(
            [
                'main = run_demo',
                '',
                "if __name__ == '__main__':",
                '    main()',
            ]
        )
        + '\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/demo/src/demo.py:1: do not bind main via alias assignment in executable surfaces; '
        'define main() or call the canonical callable directly'
    ]


def test_collect_issues_ignores_main_import_alias_without_main_guard(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        'from di_effect_tooling.repo.commands.runtime import run_demo as main\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_private_import_reexport_alias(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'tests' / 'demo.py',
        'from di_effect_tooling.repo.commands.checks.demo import _helper as helper\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'tests/demo.py:1: avoid aliasing private import di_effect_tooling.repo.commands.checks.demo._helper as helper; '
        'import it by its real name or rename the source symbol'
    ]


def test_collect_issues_flags_public_import_private_local_alias(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        'from typing import get_type_hints as _get_type_hints\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/demo/src/demo.py:1: avoid aliasing public import typing.get_type_hints as '
        '_get_type_hints; import it by its real name or use a descriptive non-private alias'
    ]


def test_collect_issues_flags_public_module_import_private_local_alias(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        'import datetime as _dt\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/demo/src/demo.py:1: avoid aliasing public import datetime as _dt; import it '
        'by its real name or use a descriptive non-private alias'
    ]


def test_collect_issues_flags_private_module_attribute_alias(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        'render_check_error = _rendering.render_check_error\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/demo/src/demo.py:1: define render_check_error directly instead of aliasing '
        '_rendering.render_check_error'
    ]


def test_collect_issues_flags_public_attribute_private_local_alias(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        '_render_markdown = opportunity_reporting._render_markdown\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/demo/src/demo.py:1: avoid aliasing public attribute '
        'opportunity_reporting._render_markdown as _render_markdown; use the source attribute '
        'directly or keep a descriptive non-private name'
    ]


def test_collect_issues_ignores_private_root_attribute_private_local_alias(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        '_render_markdown = _runtime._render_markdown\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_ignores_public_module_attribute_alias(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        'render_check_error = rendering.render_check_error\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_ignores_public_import_non_private_alias(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        'from typing import get_type_hints as get_type_hints_source\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_ignores_dunder_module_aliases(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path / 'tests' / 'demo.py',
        'import package.__main__ as package_main\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_skips_deleted_scan_paths(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    missing = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'commands'
        / 'deleted.py'
    )
    monkeypatch.setattr(
        module.public_private_alias,
        'resolve_public_private_alias_scan_paths',
        lambda _root: [missing],
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_skips_ignored_env_trees(tmp_path: Path) -> None:
    write_text_fixture(
        tmp_path
        / '.pixi'
        / 'envs'
        / 'default'
        / 'lib'
        / 'python3.12'
        / 'site-packages'
        / 'demo.py',
        'helper = _helper\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []
