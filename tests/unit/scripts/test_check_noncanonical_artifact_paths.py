"""Tests for scripts.checks.check_noncanonical_artifact_paths."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_noncanonical_artifact_paths as module

# ============================================================================
# Tests
# ============================================================================


def test_main_emits_failure_report_when_noncanonical_paths_are_detected(
    monkeypatch, tmp_path: Path
):
    reports = []
    docs_root = tmp_path / 'docs'
    doc_path = docs_root / 'guide.md'
    marker = module.NONCANONICAL_MARKERS[0]

    docs_root.mkdir()
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_cache_enabled', lambda: False)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda docs_root, repo_root=None: [doc_path])
    monkeypatch.setattr(
        module,
        'read_lines',
        lambda *args, **kwargs: ['artifact: {0}/run-001'.format(marker)],
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == reporting_module.render_check_failure_report(
        'Non-canonical artifact paths',
        issues=["docs/guide.md:1 contains non-canonical path '{0}'".format(marker)],
        hint='use var/evidence and {0}/* instead'.format(module.E2E_ARTIFACTS_ROOT),
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Non-canonical artifact paths'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_emits_success_when_artifact_paths_are_canonical(monkeypatch, tmp_path: Path):
    messages = []
    docs_root = tmp_path / 'docs'
    doc_path = docs_root / 'guide.md'

    docs_root.mkdir()
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_cache_enabled', lambda: False)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda docs_root, repo_root=None: [doc_path])
    monkeypatch.setattr(
        module, 'read_lines', lambda *args, **kwargs: ['artifact: var/evidence/run-001']
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Non-canonical artifact paths passed.']
