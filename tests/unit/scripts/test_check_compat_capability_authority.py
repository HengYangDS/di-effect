"""Tests for scripts.checks.check_compat_capability_authority."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_compat_capability_authority as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_module_import_passthrough_wrapper(tmp_path: Path, monkeypatch):
    _write(
        tmp_path / 'packages' / 'sample_pkg' / 'sample.py',
        (
            'from di_effect_compat.metadata import entry_points\n\n'
            'def load_plugins(group):\n'
            '    return entry_points(group=group)\n'
        ),
    )
    monkeypatch.setattr(
        module,
        'CANONICAL_TARGETS',
        {'di_effect_compat.metadata.entry_points': 'compat.metadata'},
    )
    monkeypatch.setattr(module, 'OWNER_PATHS', frozenset())
    monkeypatch.setattr(module, 'ALLOWED_WRAPPER_FUNCTIONS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert (
        'redundant_capability_wrapper:packages/sample_pkg/sample.py:load_plugins'
        '->di_effect_compat.metadata.entry_points'
    ) in issues


def test_collect_issues_flags_local_import_async_passthrough_wrapper(
    tmp_path: Path,
    monkeypatch,
):
    _write(
        tmp_path / 'packages' / 'sample_pkg' / 'sample.py',
        (
            'async def _to_thread(factory):\n'
            '    from di_effect_core.concurrency.asyncio import to_thread\n\n'
            '    return await to_thread(factory)\n'
        ),
    )
    monkeypatch.setattr(
        module,
        'CANONICAL_TARGETS',
        {'di_effect_core.concurrency.asyncio.to_thread': 'core.asyncio.to_thread'},
    )
    monkeypatch.setattr(module, 'OWNER_PATHS', frozenset())
    monkeypatch.setattr(module, 'ALLOWED_WRAPPER_FUNCTIONS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert (
        'redundant_capability_wrapper:packages/sample_pkg/sample.py:_to_thread'
        '->di_effect_core.concurrency.asyncio.to_thread'
    ) in issues


def test_collect_issues_skips_non_passthrough_wrapper(tmp_path: Path, monkeypatch):
    _write(
        tmp_path / 'packages' / 'sample_pkg' / 'sample.py',
        (
            'from di_effect_compat.metadata import entry_points\n\n'
            'def load_plugins(group):\n'
            '    normalized = str(group).strip()\n'
            '    return entry_points(group=normalized)\n'
        ),
    )
    monkeypatch.setattr(
        module,
        'CANONICAL_TARGETS',
        {'di_effect_compat.metadata.entry_points': 'compat.metadata'},
    )
    monkeypatch.setattr(module, 'OWNER_PATHS', frozenset())
    monkeypatch.setattr(module, 'ALLOWED_WRAPPER_FUNCTIONS', frozenset())
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_transitive_same_module_wrapper_chain(
    tmp_path: Path,
    monkeypatch,
):
    _write(
        tmp_path / 'packages' / 'sample_pkg' / 'sample.py',
        (
            'from di_effect_compat.map_backend import map_backend\n\n'
            'def pmap(value=None):\n'
            '    return map_backend(value)\n\n'
            'def to_pmap(value):\n'
            '    return pmap(value)\n'
        ),
    )
    monkeypatch.setattr(
        module,
        'CANONICAL_TARGETS',
        {'di_effect_compat.map_backend.map_backend': 'compat.map_backend'},
    )
    monkeypatch.setattr(module, 'OWNER_PATHS', frozenset())
    monkeypatch.setattr(
        module,
        'ALLOWED_WRAPPER_FUNCTIONS',
        frozenset({'packages/sample_pkg/sample.py:pmap'}),
    )
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', False)

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'redundant_capability_wrapper:packages/sample_pkg/sample.py:to_pmap'
        '->di_effect_compat.map_backend.map_backend'
    ]


def test_collect_issues_reports_stale_allowlist_wrapper(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(module, 'CANONICAL_TARGETS', {})
    monkeypatch.setattr(module, 'OWNER_PATHS', frozenset())
    monkeypatch.setattr(
        module,
        'ALLOWED_WRAPPER_FUNCTIONS',
        frozenset({'packages/sample_pkg/sample.py:load_plugins'}),
    )
    monkeypatch.setattr(module, 'FAIL_ON_STALE_ALLOWLIST', True)

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert 'stale_allowlist_wrapper:packages/sample_pkg/sample.py:load_plugins' in issues


def test_main_emits_failure_report_when_wrapper_issues_are_found(monkeypatch, tmp_path: Path):
    reports = []
    issues = [
        'redundant_capability_wrapper:packages/sample_pkg/sample.py:load_plugins'
        '->di_effect_compat.metadata.entry_points'
    ]

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_issues', lambda root: issues)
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
        'Compat capability authority',
        issues=issues,
        hint='call canonical compat or approved shim authorities directly and prune '
        'wrapper allowlists',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Compat capability authority'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_emits_success_when_wrapper_scan_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_issues', lambda root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Compat capability authority passed.']
