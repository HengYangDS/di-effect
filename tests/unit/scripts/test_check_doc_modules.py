"""Tests for scripts.checks.check_doc_modules."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_doc_modules as module

# ============================================================================
# Tests
# ============================================================================


def _prepare_cli_args(_ctx, **kwargs):
    return SimpleNamespace(paths=kwargs['paths'])


def test_run_emits_failure_report_when_local_module_reference_is_missing(
    monkeypatch, tmp_path: Path
):
    reports = []
    doc_path = tmp_path / 'docs' / 'guide.md'
    missing = [('scripts.demo', doc_path, 4, 'python -m scripts.demo --help')]

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(module, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [doc_path])
    monkeypatch.setattr(module, '_check_modules', lambda md_paths, root: missing)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.run(  # type: ignore[misc]
        None,
        paths=['docs'],
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == reporting_module.render_check_failure_report(
        'Doc module commands',
        issues=module._format_missing(missing, tmp_path),  # noqa: SLF001
        hint=(
            'update python -m examples to reference existing local modules or '
            'mark placeholders explicitly'
        ),
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Doc module commands'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_local_module_references_are_valid(monkeypatch, tmp_path: Path):
    messages = []
    doc_path = tmp_path / 'docs' / 'guide.md'

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(module, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [doc_path])
    monkeypatch.setattr(module, '_check_modules', lambda md_paths, root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.run(  # type: ignore[misc]
        None,
        paths=['docs'],
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == ['Doc module commands passed.']
