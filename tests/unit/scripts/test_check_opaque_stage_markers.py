"""Tests for scripts.checks.check_opaque_stage_markers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_opaque_stage_markers as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_reports_missing_target_file(tmp_path: Path):
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/guides/reference/runbook-registry.md',),
    )
    assert len(issues) == 1
    assert 'missing target path' in issues[0]


def test_collect_issues_detects_p_style_stage_markers(tmp_path: Path):
    target = tmp_path / 'docs/guides/reference/runbook-registry.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('Run P1-01 and then close after P2 lock.\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/guides/reference/runbook-registry.md',),
    )
    assert len(issues) == 2
    assert 'P1-01' in issues[0] or 'P1-01' in issues[1]
    assert 'P2' in issues[0] or 'P2' in issues[1]


def test_collect_issues_accepts_semantic_stage_markers(tmp_path: Path):
    target = tmp_path / 'docs/guides/reference/runbook-registry.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('Run BI-01 and move to boundary_hardening stage.\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/guides/reference/runbook-registry.md',),
    )
    assert issues == []


def test_collect_issues_expands_directory_targets(tmp_path: Path):
    docs_root = tmp_path / 'docs' / 'planning' / '02'
    docs_root.mkdir(parents=True, exist_ok=True)
    (docs_root / 'A.md').write_text('Stage baseline_alignment is green.\n', encoding='utf-8')
    (docs_root / 'B.md').write_text(
        'Move to runtime_enforcement after docs_governance.\n', encoding='utf-8'
    )
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/planning/02',),
    )
    assert issues == []


def test_main_emits_failure_report_when_opaque_markers_are_found(monkeypatch, tmp_path: Path):
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda _root: ['docs/guide.md:4: forbidden marker "P1-01" (replace step ids)'],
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
        'Opaque stage marker',
        issues=['docs/guide.md:4: forbidden marker "P1-01" (replace step ids)'],
        hint='replace opaque P* stage markers with semantic identifiers or semantic stage names',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Opaque stage marker'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_emits_success_when_no_opaque_markers_are_found(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_collect_issues', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Opaque stage marker passed.']
