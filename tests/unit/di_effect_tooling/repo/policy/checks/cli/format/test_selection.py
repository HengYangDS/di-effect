"""Tests for the format-selection CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.format.selection as module
import di_effect_tooling.repo.policy.checks.surfaces.format.selection as inspection_module
from tests._policy_check_cli_reporting_support import capture_lines
from tests._policy_check_cli_reporting_support import capture_reports

# ============================================================================
# Tests
# ============================================================================


def test_resolve_scope_paths_normalizes_changed_paths(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        inspection_module,
        'git_changed_files',
        lambda _root, _base, _head: ['./docs/todo.txt', 'docs\\todo.txt', ''],
    )

    scope_paths, error = inspection_module.resolve_format_selection_scope_paths(
        tmp_path,
        changed_only=True,
        base='origin/dev',
        head='HEAD',
    )

    assert error is None
    assert scope_paths == ('docs/todo.txt',)


def test_main_emits_failure_report_on_violations(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
    result = inspection_module.FormatSelectionCheckResult(
        scope_paths=None,
        scope_error=None,
        file_violations=(('old.yaml', 'use TOML'),),
        violations=(('docs/notes.txt', '.txt'),),
        json_violations=(('config/app.json', 'migrate to TOML'),),
        json_allowlist_violations=('docs/payload.json',),
        exception_issues=('format exception owner missing: docs/payload.json',),
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'collect_format_selection_check_result',
        lambda root, *, changed_only, base, head: result,  # noqa: ARG005
    )
    exit_code = module.main([])

    assert exit_code == 1
    assert 'old.yaml: use TOML' in reports[0][0]
    assert reports == [
        (
            module.render_failure_report(result, changed_only=False),  # noqa: SLF001
            {
                'level': 'error',
                'report_type': 'format_selection',
                'report_title': module.CHECK_TITLE,
                'report_sections': module._failure_report_sections(  # noqa: SLF001
                    result,
                    changed_only=False,
                ),
            },
        )
    ]


def test_main_changed_only_uses_changed_scope_and_emits_success(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    captured = {}
    messages = capture_lines(monkeypatch)

    def _collect(root: object, *, changed_only: object, base: object, head: object) -> object:  # noqa: ANN001
        captured['root'] = root
        captured['changed_only'] = changed_only
        captured['base'] = base
        captured['head'] = head
        return inspection_module.FormatSelectionCheckResult(
            scope_paths=('docs/todo.txt',),
            scope_error=None,
            violations=(),
            json_violations=(),
            json_allowlist_violations=(),
            exception_issues=(),
        )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'collect_format_selection_check_result', _collect)

    exit_code = module.main(['--changed-only'])

    assert exit_code == 0
    assert captured == {
        'root': tmp_path,
        'changed_only': True,
        'base': None,
        'head': None,
    }
    assert messages == ['Format selection passed: changed scope: 1 file(s).']


def test_main_changed_only_returns_usage_error_when_diff_unavailable(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'collect_format_selection_check_result',
        lambda root, *, changed_only, base, head: inspection_module.FormatSelectionCheckResult(  # noqa: ARG005
            scope_paths=None,
            scope_error='failed to resolve changed files for --changed-only scope',
            violations=(),
            json_violations=(),
            json_allowlist_violations=(),
            exception_issues=(),
        ),
    )

    exit_code = module.main(['--changed-only'])

    assert exit_code == 2
    assert messages == [
        'Format selection error: failed to resolve changed files for --changed-only scope.'
    ]
