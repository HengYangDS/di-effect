"""Tests for scripts.checks.check_doc_format."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_doc_format as module

# ============================================================================
# Tests
# ============================================================================


def test_run_treats_missing_default_baseline_as_empty_set(monkeypatch, tmp_path: Path):
    reports = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_print_header', lambda: None)
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda *_args, **_kwargs: ['guide.md:2 - Missing space after # in heading'],
    )
    monkeypatch.setattr(
        module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            baseline='docs/.format_baseline.txt',
            baseline_is_default=True,
            update_baseline=False,
            no_baseline=False,
            warn_only=False,
            jobs=0,
            paths=[],
        )
    )

    assert code == 1
    assert reports == [
        (
            module._render_failure_report(  # noqa: SLF001
                ['guide.md:2 - Missing space after # in heading'],
                0,
            ),
            {'level': 'error'},
        )
    ]


def test_run_fails_when_custom_baseline_is_missing(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_print_header', lambda: None)
    monkeypatch.setattr(module, '_collect_issues', lambda *_args, **_kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            baseline='var/custom/doc-format-baseline.txt',
            baseline_is_default=False,
            update_baseline=False,
            no_baseline=False,
            warn_only=False,
            jobs=0,
            paths=[],
        )
    )

    assert code == 2
    assert messages == ['Doc format error: baseline not found: var/custom/doc-format-baseline.txt.']


def test_update_baseline_requires_path(monkeypatch, tmp_path: Path):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_print_header', lambda: None)
    monkeypatch.setattr(module, '_collect_issues', lambda *_args, **_kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            baseline=None,
            baseline_is_default=True,
            update_baseline=True,
            no_baseline=False,
            warn_only=False,
            jobs=0,
            paths=[],
        )
    )

    assert code == 2
    assert messages == ['Doc format error: --update-baseline requires a baseline path.']


def test_report_issues_emits_structured_failure_report(monkeypatch):
    reports = []
    issues = [
        'guide.md:2 - Missing space after # in heading',
        'guide.md:5 - Trailing whitespace',
        'reference.md:8 - Code fence missing language identifier',
    ]
    monkeypatch.setattr(
        module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    exit_code = module._report_issues(issues, 2)  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            module._render_failure_report(issues, 2),  # noqa: SLF001
            {'level': 'error'},
        )
    ]


def test_run_marks_config_baseline_as_non_default(monkeypatch):
    captured = {}
    monkeypatch.setattr(
        module,
        'prepare_cli_args',
        lambda *_args, **_kwargs: SimpleNamespace(
            baseline=None,
            baseline_is_default=True,
            update_baseline=False,
            no_baseline=False,
            warn_only=False,
            jobs=0,
            paths=[],
            applied_sources={'baseline': 'file'},
        ),
    )
    monkeypatch.setattr(
        module,
        '_run',
        lambda args: captured.update({'args': args}) or 0,
    )

    exit_code = module.run(
        ctx=None,
        baseline=None,
        update_baseline=False,
        no_baseline=False,
        warn_only=False,
        jobs=0,
        config_path=None,
        config_section=None,
        log_json=False,
        paths=[],
    )

    assert exit_code == 0
    assert captured['args'].baseline_is_default is False
