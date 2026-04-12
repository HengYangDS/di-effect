"""Tests for scripts.checks.check_script_private_access."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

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


def test_collect_issues_scopes_stale_allowlist_to_requested_paths(tmp_path: Path, monkeypatch):
    _write(
        tmp_path / 'scripts' / 'gamma' / 'service.py',
        'from scripts.delta._internal import value\n',
    )
    monkeypatch.setattr(
        module,
        'ALLOWED_PAIRS',
        frozenset(
            {
                'scripts/alpha/service.py|scripts.beta._internal',
                'scripts/gamma/service.py|scripts.delta._internal',
            }
        ),
    )
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', True)

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        [Path('scripts/alpha/service.py')],
    )

    assert issues == ['stale_allowlist_pair:scripts/alpha/service.py|scripts.beta._internal']


def test_collect_issues_skips_ast_for_sources_without_script_import_hints(
    tmp_path: Path, monkeypatch
):
    _write(
        tmp_path / 'scripts' / 'alpha' / 'service.py',
        'from pathlib import Path\nVALUE = Path.cwd()\n',
    )

    def _fail_parse(*args, **kwargs):  # noqa: ANN001
        raise AssertionError('ast.parse should not run without script import hints')

    monkeypatch.setattr(module.ast, 'parse', _fail_parse)  # noqa: SLF001
    monkeypatch.setattr(module, 'ALLOWED_PAIRS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_rejects_utf8_bom(tmp_path: Path):
    path = tmp_path / 'scripts' / 'alpha' / 'service.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b'\xef\xbb\xbffrom scripts.beta._internal import value\n')

    with pytest.raises(UnicodeDecodeError, match='UTF-8 BOM'):
        module._collect_issues(tmp_path)  # noqa: SLF001


def test_main_emits_failure_report_for_private_access_violations(monkeypatch, tmp_path: Path):
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda _root, _paths=None: [
            'forbidden_private_access:scripts/alpha/service.py|scripts.beta._internal'
        ],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Script private access',
        issues=['forbidden_private_access:scripts/alpha/service.py|scripts.beta._internal'],
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Script private access'
    assert kwargs['report_sections'][0]['title'] == 'Summary'
    assert kwargs['report_sections'][1]['title'] == 'Issues'


def test_main_scopes_to_requested_paths(monkeypatch, tmp_path: Path):
    reports = []
    _write(
        tmp_path / 'scripts' / 'alpha' / 'service.py',
        'from scripts.beta._internal import value\n',
    )
    _write(
        tmp_path / 'scripts' / 'gamma' / 'service.py',
        'from scripts.delta._internal import value\n',
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, 'ALLOWED_PAIRS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main(['scripts/alpha/service.py'])

    assert exit_code == 1
    report, kwargs = reports[0]
    assert kwargs['level'] == 'error'
    assert 'forbidden_private_access:scripts/alpha/service.py|scripts.beta._internal' in report
    assert 'scripts/gamma/service.py' not in report


def test_main_emits_success_when_no_private_access_violations_exist(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_collect_issues', lambda _root, _paths=None: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Script private access passed.']
