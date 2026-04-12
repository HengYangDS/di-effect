"""Tests for scripts.checks.check_cli_framework."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_cli_framework as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_path_matches_prefix_accepts_exact_and_nested():
    assert module._path_matches_prefix('scripts', 'scripts')  # noqa: SLF001
    assert module._path_matches_prefix('scripts/check.py', 'scripts')  # noqa: SLF001
    assert not module._path_matches_prefix('scripts_extra/check.py', 'scripts')  # noqa: SLF001


def test_scan_files_flags_direct_click_import_in_enforced_prefix(tmp_path: Path):
    root = tmp_path
    target = root / 'packages' / 'di-effect-cli' / 'doctor.py'
    _write(target, 'import click\n')
    violations = module._scan_files(root, [target])  # noqa: SLF001
    assert violations == [
        ('packages/di-effect-cli/doctor.py', 1, 'direct click import: import click')
    ]


def test_scan_files_allows_click_import_outside_enforced_prefix(tmp_path: Path):
    root = tmp_path
    target = root / 'packages' / 'di-effect-tooling' / 'runtime.py'
    _write(target, 'import click\n')
    violations = module._scan_files(root, [target])  # noqa: SLF001
    assert violations == []


def test_run_emits_cache_skip(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)
    monkeypatch.setattr(module, '_collect_candidates', lambda root, pathspecs: [])
    monkeypatch.setattr(module, '_resolve_cache_enabled', lambda: True)
    monkeypatch.setattr(module, '_resolve_cache_path', lambda root: tmp_path / 'cache.json')
    monkeypatch.setattr(
        module, '_load_cache', lambda path: {'cli_framework': {'fingerprint': 'abc'}}
    )
    monkeypatch.setattr(module, '_compute_fingerprint', lambda candidates: 'abc')

    exit_code = module._run(SimpleNamespace(root=None, paths=None))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['CLI framework skipped: cache hit.']


def test_run_emits_failure_report_for_framework_violations(monkeypatch, tmp_path: Path):
    reports = []

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_candidates', lambda _root, _pathspecs: [])
    monkeypatch.setattr(module, '_resolve_cache_enabled', lambda: False)
    monkeypatch.setattr(
        module,
        '_scan_files',
        lambda _root, _candidates: [
            ('packages/di-effect-cli/doctor.py', 7, 'direct click import: import click')
        ],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(SimpleNamespace(root=None, paths=None))  # noqa: SLF001

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'CLI framework',
        issues=['packages/di-effect-cli/doctor.py:7: direct click import: import click'],
        hint='use framework CLI adapters instead of direct argparse/click/typer imports in enforced surfaces',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'CLI framework'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_framework_usage_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_candidates', lambda _root, _pathspecs: [])
    monkeypatch.setattr(module, '_resolve_cache_enabled', lambda: False)
    monkeypatch.setattr(module, '_scan_files', lambda _root, _candidates: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(SimpleNamespace(root=None, paths=None))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['CLI framework passed.']
