"""Tests for scripts.checks.check_path_resolution_wrappers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import ANY

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_path_resolution_wrappers as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_passthrough_wrapper(tmp_path: Path, monkeypatch):
    _write(
        tmp_path / 'scripts' / 'maintenance' / 'sample.py',
        (
            'from di_effect_tooling.repo.paths.resolution import resolve_repo_path\n\n'
            'def _resolve_path(root, value):\n'
            '    return resolve_repo_path(root, value)\n'
        ),
    )
    monkeypatch.setattr(module, 'ALLOWED_WRAPPERS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert 'redundant_path_wrapper:scripts/maintenance/sample.py:_resolve_path' in issues


def test_collect_issues_skips_non_passthrough_wrapper(tmp_path: Path, monkeypatch):
    _write(
        tmp_path / 'scripts' / 'maintenance' / 'sample.py',
        (
            'from di_effect_tooling.repo.paths.resolution import resolve_repo_path\n\n'
            'def _resolve_path(root, value):\n'
            '    token = str(value).strip()\n'
            '    return resolve_repo_path(root, token)\n'
        ),
    )
    monkeypatch.setattr(module, 'ALLOWED_WRAPPERS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []


def test_collect_issues_reports_stale_allowlist_wrapper(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(
        module,
        'ALLOWED_WRAPPERS',
        frozenset({'scripts/maintenance/sample.py:_resolve_path'}),
    )
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', True)
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert 'stale_allowlist_wrapper:scripts/maintenance/sample.py:_resolve_path' in issues


def test_main_emits_failure_report_when_wrapper_issues_are_found(monkeypatch, tmp_path: Path):
    reports = []
    issues = ['redundant_path_wrapper:scripts/maintenance/sample.py:_resolve_path']

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_issues', lambda root: issues)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Path-resolution wrappers',
                issues=issues,
                hint='call canonical resolver helpers directly and prune stale allowlist wrappers',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_main_emits_success_when_wrapper_scan_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_issues', lambda root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Path-resolution wrappers passed.']
