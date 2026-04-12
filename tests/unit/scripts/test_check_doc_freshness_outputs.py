"""Output tests for scripts.checks.check_doc_freshness."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_doc_freshness as module
from tests._toml import write_toml_text_file


def _prepare_cli_args(_ctx, **kwargs):
    return SimpleNamespace(**kwargs)


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_failure_report_when_freshness_violations_exist(monkeypatch, tmp_path: Path):
    reports = []
    config_path = tmp_path / 'policy.toml'
    doc_path = tmp_path / 'docs' / 'guide.md'
    failures = ['docs/guide.md: Last Updated is 45 days old (max 30)']

    write_toml_text_file(config_path, '')
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(module, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'normalize_path', lambda path, root: config_path)
    monkeypatch.setattr(module, '_load_policy', lambda path: {})
    monkeypatch.setattr(module, '_load_doc_classes', lambda policy: ['guide'])
    monkeypatch.setattr(module, '_resolve_docs_to_check', lambda **kwargs: [doc_path])
    monkeypatch.setattr(module, '_check_docs', lambda paths, classes: (failures, []))
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.run(  # type: ignore[misc]
        None,
        governance_config='policy.toml',
        changed_only=True,
        base=None,
        head=None,
        propose_archive=False,
        config_path=None,
        config_section=None,
        log_json=False,
        paths=[],
    )

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == reporting_module.render_check_failure_report(
        'Document freshness',
        issues=failures,
        hint='update freshness metadata or archive stale docs according to the governance policy',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Document freshness'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_freshness_checks_pass(monkeypatch, tmp_path: Path):
    messages = []
    config_path = tmp_path / 'policy.toml'
    doc_path = tmp_path / 'docs' / 'guide.md'

    write_toml_text_file(config_path, '')
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(module, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'normalize_path', lambda path, root: config_path)
    monkeypatch.setattr(module, '_load_policy', lambda path: {})
    monkeypatch.setattr(module, '_load_doc_classes', lambda policy: ['guide'])
    monkeypatch.setattr(module, '_resolve_docs_to_check', lambda **kwargs: [doc_path])
    monkeypatch.setattr(module, '_check_docs', lambda paths, classes: ([], []))
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.run(  # type: ignore[misc]
        None,
        governance_config='policy.toml',
        changed_only=True,
        base=None,
        head=None,
        propose_archive=False,
        config_path=None,
        config_section=None,
        log_json=False,
        paths=[],
    )

    assert exit_code == 0
    assert messages == ['Document freshness passed.']
