"""Tests for scripts.checks.check_active_legacy_terms."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_active_legacy_terms as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_reports_missing_target_file(tmp_path: Path):
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
    )
    assert len(issues) == 1
    assert 'missing target file' in issues[0]


def test_collect_issues_flags_forbidden_legacy_term_without_context(tmp_path: Path):
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('TaskMaster runtime remains enabled.\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
    )
    assert len(issues) == 1
    assert 'TaskMaster' in issues[0]


def test_collect_issues_flags_claim_centric_kernel_language(tmp_path: Path):
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        'The claim-centric living system remains the active kernel.\n', encoding='utf-8'
    )
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
    )
    assert len(issues) == 1
    assert 'claim-centric kernel' in issues[0]


def test_collect_issues_flags_fixed_seat_numerology(tmp_path: Path):
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        'Stable control surface is 1 human + 1 coordinator + 6 core worker seats + 2 optional expansion seats.\n',
        encoding='utf-8',
    )
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
    )
    assert len(issues) == 1
    assert 'fixed seat numerology' in issues[0]


def test_collect_issues_flags_legacy_universal_gate_event_type(tmp_path: Path):
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('The active report still reads universal_gate.run rows.\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
    )
    assert len(issues) == 1
    assert 'legacy universal-gate event type' in issues[0]


def test_collect_issues_flags_chronicle_events_residue(tmp_path: Path):
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        'The active runtime still imports chronicle_events helpers.\n', encoding='utf-8'
    )
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
    )
    assert len(issues) == 1
    assert 'chronicle_events residue' in issues[0]


def test_collect_issues_flags_legacy_type_chronicle_shim(tmp_path: Path):
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        'Chronicle rows still expose legacy_type in active execution.\n', encoding='utf-8'
    )
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
    )
    assert len(issues) == 1
    assert 'legacy_type chronicle shim' in issues[0]


def test_collect_issues_flags_opportunity_telemetry_residue(tmp_path: Path):
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        'Active runtime still imports di_effect_tooling.repo.opportunity_telemetry.\n',
        encoding='utf-8',
    )
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
    )
    assert len(issues) == 1
    assert 'opportunity_telemetry residue' in issues[0]


def test_collect_issues_flags_workflow_telemetry_residue(tmp_path: Path):
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        'Active code still imports di_effect_tooling.workflow.telemetry.\n', encoding='utf-8'
    )
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
    )
    assert len(issues) == 1
    assert 'workflow.telemetry residue' in issues[0]


def test_allows_legacy_context_requires_explicit_context() -> None:
    assert (
        module._allows_legacy_context(
            'Chronicle rows still expose legacy_type in active execution.'
        )
        is False
    )  # noqa: SLF001


def test_allows_legacy_context_accepts_explicit_legacy_residue_note() -> None:
    assert (
        module._allows_legacy_context('legacy residue remains documented for migration only.')
        is True
    )  # noqa: SLF001


def test_collect_issues_allows_legacy_term_in_historical_context(tmp_path: Path):
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('Historical TaskMaster baseline kept for migration note.\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
    )
    assert issues == []


def test_collect_issues_passes_without_forbidden_terms(tmp_path: Path):
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('Control plane remains provider-agnostic in active mode.\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
    )
    assert issues == []


def test_collect_issues_allows_historical_filename_tokens(tmp_path: Path):
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        '[BP-023](bp-023-claim-centric-living-system-blueprint.md): Subject-Transition Kernel Blueprint\n',
        encoding='utf-8',
    )
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
    )
    assert issues == []


def test_collect_issues_allows_sentinel_token_declaration_lines(tmp_path: Path):
    target = tmp_path / 'scripts' / 'checks' / 'check_work_tracking_provider_contract.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("    'taskmaster',\n", encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('scripts/checks/check_work_tracking_provider_contract.py',),
    )
    assert issues == []


def test_main_emits_failure_report_when_active_scope_uses_legacy_terms(monkeypatch, tmp_path: Path):
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda _root: ['docs/active.md:1: forbidden legacy term "TaskMaster" in active scope'],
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
        'Active-scope legacy term',
        issues=['docs/active.md:1: forbidden legacy term "TaskMaster" in active scope'],
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Active-scope legacy term'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_emits_success_when_active_scope_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_collect_issues', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Active-scope legacy term passed.']
