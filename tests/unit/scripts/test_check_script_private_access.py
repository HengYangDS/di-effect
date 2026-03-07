"""Tests for scripts.checks.check_script_private_access."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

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
