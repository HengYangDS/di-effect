"""Tests for scripts.checks.check_script_literals."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_script_literals

# ============================================================================
# Tests
# ============================================================================


def test_parse_args_supports_changed_only_and_diff_window():
    parsed = check_script_literals._parse_args(  # noqa: SLF001
        ['--changed-only', '--base', 'origin/main', '--head', 'HEAD', 'scripts/checks/demo.py']
    )
    assert parsed.changed_only is True
    assert parsed.base == 'origin/main'
    assert parsed.head == 'HEAD'
    assert parsed.paths == ['scripts/checks/demo.py']


def test_resolve_scan_paths_filters_to_supported_suffixes(tmp_path: Path):
    py_file = tmp_path / 'scripts' / 'checks' / 'demo.py'
    txt_file = tmp_path / 'scripts' / 'checks' / 'notes.txt'
    py_file.parent.mkdir(parents=True, exist_ok=True)
    py_file.write_text("print('ok')\n", encoding='utf-8')
    txt_file.write_text('not in scan suffixes\n', encoding='utf-8')

    args = check_script_literals._parse_args(  # noqa: SLF001
        [py_file.as_posix(), txt_file.as_posix()]
    )
    resolved = check_script_literals._resolve_scan_paths(tmp_path, args)  # noqa: SLF001
    assert resolved == [py_file.resolve()]


def test_resolve_scan_paths_uses_changed_only_git_scope(tmp_path: Path, monkeypatch):
    path = tmp_path / 'scripts' / 'checks' / 'demo.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("print('ok')\n", encoding='utf-8')

    monkeypatch.setattr(
        check_script_literals,
        'git_changed_files',
        lambda _root, _base, _head, include_untracked=False: ['scripts/checks/demo.py'],  # noqa: ARG005
    )
    args = check_script_literals._parse_args(['--changed-only'])  # noqa: SLF001
    resolved = check_script_literals._resolve_scan_paths(tmp_path, args)  # noqa: SLF001
    assert resolved == [path.resolve()]


def test_main_emits_failure_report_for_script_literals(monkeypatch, tmp_path: Path):
    reports = []
    path = tmp_path / 'scripts' / 'checks' / 'demo.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("print('ok')\n", encoding='utf-8')
    issues = ["scripts/checks/demo.py:1 contains hard-coded 'resource path'"]
    hint = 'use resource.uri (res://) and resource pack entries instead of literal paths'
    report_sections = reporting_module._check_failure_sections(  # noqa: SLF001
        issues=issues,
        hint=hint,
    )

    monkeypatch.setattr(
        check_script_literals,
        '_parse_args',
        lambda _argv: check_script_literals.SimpleNamespace(  # noqa: SLF001
            changed_only=False,
            base=None,
            head=None,
            paths=[],
        ),
    )
    monkeypatch.setattr(check_script_literals, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_script_literals,
        '_resolve_scan_paths',
        lambda _root, _args: [path.resolve()],
    )  # noqa: SLF001
    monkeypatch.setattr(
        check_script_literals,
        '_collect_path_issues',
        lambda _path, _root: ["scripts/checks/demo.py:1 contains hard-coded 'resource path'"],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check_script_literals.main([])

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Script literals',
                issues=issues,
                hint=hint,
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'Script literals',
                'report_sections': report_sections,
            },
        )
    ]


def test_main_emits_success_when_no_script_literals_exist(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(
        check_script_literals,
        '_parse_args',
        lambda _argv: check_script_literals.SimpleNamespace(  # noqa: SLF001
            changed_only=False,
            base=None,
            head=None,
            paths=[],
        ),
    )
    monkeypatch.setattr(check_script_literals, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_script_literals,
        '_resolve_scan_paths',
        lambda _root, _args: [],
    )  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_script_literals.main([])

    assert exit_code == 0
    assert messages == ['Script literals passed.']
