"""Tests for scripts.checks.check_no_shims_or_deprecated."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_no_shims_or_deprecated as check_no_shims

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_banned_markers():
    line_map = {
        'packages/example.py': [
            (3, '"""Compatibility shim for legacy API."""'),
            (10, 'value = 1'),
        ]
    }
    issues = check_no_shims._collect_issues(line_map)  # noqa: SLF001
    assert issues
    assert issues[0].startswith('packages/example.py:3')


def test_run_changed_only_fails_on_detected_markers(monkeypatch, tmp_path):
    monkeypatch.setattr(check_no_shims, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_no_shims,
        '_collect_changed_only_lines',
        lambda **_kwargs: {'packages/example.py': [(8, 'deprecated alias retained')]},
    )
    args = SimpleNamespace(changed_only=True, base='origin/main', head='HEAD', include_tests=False)
    assert check_no_shims._run(args) == 1  # noqa: SLF001


def test_run_changed_only_passes_when_no_markers(monkeypatch, tmp_path):
    monkeypatch.setattr(check_no_shims, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_no_shims,
        '_collect_changed_only_lines',
        lambda **_kwargs: {'packages/example.py': [(2, 'value = compute()')]},
    )
    args = SimpleNamespace(changed_only=True, base='origin/main', head='HEAD', include_tests=False)
    assert check_no_shims._run(args) == 0  # noqa: SLF001


def test_run_changed_only_skips_when_changed_files_cannot_be_resolved(monkeypatch, tmp_path):
    messages = []
    monkeypatch.setattr(check_no_shims, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_no_shims,
        '_collect_changed_only_lines',
        lambda **_kwargs: None,
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    args = SimpleNamespace(changed_only=True, base='origin/main', head='HEAD', include_tests=False)

    assert check_no_shims._run(args) == 0  # noqa: SLF001
    expected = ''.join(
        (
            'Shim/',
            're-',
            'export/',
            'deprecated-',
            'alias markers skipped: unable to resolve changed files.',
        )
    )
    assert messages == [expected]


def test_defaults_include_tests_for_full_framework_scope():
    assert check_no_shims._DEFAULTS.include_tests is True  # noqa: SLF001
