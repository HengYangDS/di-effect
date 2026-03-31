"""Tests for scripts.checks.check_script_private_access."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import ANY

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_script_private_access as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_non_allowlisted_private_access(tmp_path: Path, monkeypatch):
    _write(
        tmp_path / 'scripts' / 'alpha' / 'service.py',
        'from scripts.beta._internal import value\n',
    )
    monkeypatch.setattr(module, 'ALLOWED_PAIRS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert 'forbidden_private_access:scripts/alpha/service.py|scripts.beta._internal' in issues


def test_collect_issues_allows_allowlisted_pair(tmp_path: Path, monkeypatch):
    _write(
        tmp_path / 'scripts' / 'alpha' / 'service.py',
        'from scripts.beta._internal import value\n',
    )
    monkeypatch.setattr(
        module,
        'ALLOWED_PAIRS',
        frozenset({'scripts/alpha/service.py|scripts.beta._internal'}),
    )
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []


def test_collect_issues_reports_stale_allowlist_pair(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(
        module,
        'ALLOWED_PAIRS',
        frozenset({'scripts/alpha/service.py|scripts.beta._internal'}),
    )
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', True)
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert 'stale_allowlist_pair:scripts/alpha/service.py|scripts.beta._internal' in issues


def test_main_emits_failure_report_for_private_access_violations(monkeypatch, tmp_path: Path):
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda _root: ['forbidden_private_access:scripts/alpha/service.py|scripts.beta._internal'],
    )  # noqa: SLF001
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
                'Script private access',
                issues=['forbidden_private_access:scripts/alpha/service.py|scripts.beta._internal'],
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': ANY,
                'report_sections': ANY,
            },
        )
    ]


def test_main_emits_success_when_no_private_access_violations_exist(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_collect_issues', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Script private access passed.']
