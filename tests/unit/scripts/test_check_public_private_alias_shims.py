"""Tests for scripts.checks.check_public_private_alias_shims."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_public_private_alias_shims as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_public_private_alias_shim(tmp_path: Path) -> None:
    _write(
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
    _write(
        tmp_path / 'scripts' / 'demo.py',
        'exported = _different_name\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/demo.py:1: avoid aliasing private name _different_name as exported; define '
        'exported directly or rename the source symbol'
    ]


def test_collect_issues_flags_private_local_assignment_alias(tmp_path: Path) -> None:
    _write(
        tmp_path / 'scripts' / 'demo.py',
        '_scan_roots = SCAN_ROOTS\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/demo.py:1: avoid aliasing public name SCAN_ROOTS as _scan_roots; use the '
        'source symbol directly or keep a descriptive non-private name'
    ]


def test_collect_issues_flags_private_import_reexport_alias(tmp_path: Path) -> None:
    _write(
        tmp_path / 'tests' / 'demo.py',
        'from scripts.checks.demo import _helper as helper\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'tests/demo.py:1: avoid aliasing private import scripts.checks.demo._helper as helper; '
        'import it by its real name or rename the source symbol'
    ]


def test_collect_issues_flags_public_import_private_local_alias(tmp_path: Path) -> None:
    _write(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        'from typing import get_type_hints as _get_type_hints\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/demo/src/demo.py:1: avoid aliasing public import typing.get_type_hints as '
        '_get_type_hints; import it by its real name or use a descriptive non-private alias'
    ]


def test_collect_issues_flags_public_module_import_private_local_alias(tmp_path: Path) -> None:
    _write(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        'import datetime as _dt\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/demo/src/demo.py:1: avoid aliasing public import datetime as _dt; import it '
        'by its real name or use a descriptive non-private alias'
    ]


def test_collect_issues_flags_private_module_attribute_alias(tmp_path: Path) -> None:
    _write(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        'render_check_error = _rendering.render_check_error\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'packages/demo/src/demo.py:1: define render_check_error directly instead of aliasing '
        '_rendering.render_check_error'
    ]


def test_collect_issues_flags_public_attribute_private_local_alias(tmp_path: Path) -> None:
    _write(
        tmp_path / 'scripts' / 'demo.py',
        '_render_markdown = opportunity_runtime._render_markdown\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'scripts/demo.py:1: avoid aliasing public attribute '
        'opportunity_runtime._render_markdown as _render_markdown; use the source attribute '
        'directly or keep a descriptive non-private name'
    ]


def test_collect_issues_ignores_private_root_attribute_private_local_alias(tmp_path: Path) -> None:
    _write(
        tmp_path / 'scripts' / 'demo.py',
        '_render_markdown = _runtime._render_markdown\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_ignores_public_module_attribute_alias(tmp_path: Path) -> None:
    _write(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        'render_check_error = rendering.render_check_error\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_ignores_public_import_non_private_alias(tmp_path: Path) -> None:
    _write(
        tmp_path / 'packages' / 'demo' / 'src' / 'demo.py',
        'from typing import get_type_hints as get_type_hints_source\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_ignores_dunder_module_aliases(tmp_path: Path) -> None:
    _write(
        tmp_path / 'tests' / 'demo.py',
        'import package.__main__ as package_main\n',
    )

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_main_reports_success_when_no_alias_shims_exist(monkeypatch, tmp_path: Path) -> None:
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_collect_issues', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(
        module, 'emit_check_success', lambda title, **kwargs: messages.append((title, kwargs))
    )  # noqa: E501

    exit_code = module.main()

    assert exit_code == 0
    assert messages == [('Public/private alias shims', {})]
