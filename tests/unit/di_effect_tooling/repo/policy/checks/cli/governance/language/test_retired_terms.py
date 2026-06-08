"""Tests for di_effect_tooling.repo.policy.checks.cli.governance.language.retired_terms."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.checks.rendering as rendering_module
import di_effect_tooling.cli.reporting.checks.report as reporting_module
import di_effect_tooling.repo.policy.checks.cli.governance.language.retired_terms as module
from di_effect_tooling.repo.policy.metadata import load_retired_term_policy
from di_effect_tooling.repo.runtime.paths.root import repo_root
from tests._policy_check_cli_reporting_support import capture_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _retired_term_policy() -> object:
    return load_retired_term_policy(repo_root())


def _observe_only_policy() -> object:
    return {
        'target_paths': ('docs/active.md',),
        'allowed_context_patterns': (),
        'allowed_context_tokens_cjk': (),
        'exempt_global_line_tokens': (),
        'line_exemptions_by_path': {},
        'retired_terms': (
            {
                'label': 'pivot ontology residue',
                'replacement': 'subject-native routing',
                'enforcement': 'observe',
                'target_paths': ('docs/active.md',),
                'patterns': (re.compile(r'\bpivot\b', re.IGNORECASE),),
            },
        ),
    }


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_reports_missing_target_file(tmp_path: Path) -> None:
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
        retired_term_policy=_retired_term_policy(),
    )
    assert len(issues) == 1
    assert 'missing target file' in issues[0]


def test_tracked_retired_term_policy_targets_exist() -> None:
    root = repo_root()

    issues = module._collect_issues(root, retired_term_policy=_retired_term_policy())  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_forbidden_retired_term_without_context(tmp_path: Path) -> None:
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('TaskMaster runtime remains enabled.\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
        retired_term_policy=_retired_term_policy(),
    )
    assert len(issues) == 1
    assert 'TaskMaster' in issues[0]
    assert 'provider-agnostic work tracking' in issues[0]


def test_collect_issues_flags_claim_centric_kernel_language(tmp_path: Path) -> None:
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        'The claim-centric living system remains the active kernel.\n', encoding='utf-8'
    )
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
        retired_term_policy=_retired_term_policy(),
    )
    assert len(issues) == 1
    assert 'claim-centric kernel' in issues[0]


def test_collect_issues_flags_fixed_seat_numerology(tmp_path: Path) -> None:
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        'Stable control surface is 1 human + 1 coordinator + 6 core worker seats + 2 optional expansion seats.\n',
        encoding='utf-8',
    )
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
        retired_term_policy=_retired_term_policy(),
    )
    assert len(issues) == 1
    assert 'fixed seat numerology' in issues[0]


def test_collect_issues_flags_retired_universal_gate_event_type(tmp_path: Path) -> None:
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('The active report still reads universal_gate.run rows.\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
        retired_term_policy=_retired_term_policy(),
    )
    assert len(issues) == 1
    assert 'historical universal-gate event type' in issues[0]


def test_collect_issues_flags_chronicle_events_residue(tmp_path: Path) -> None:
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        'The active runtime still imports chronicle_events helpers.\n', encoding='utf-8'
    )
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
        retired_term_policy=_retired_term_policy(),
    )
    assert len(issues) == 1
    assert 'chronicle_events residue' in issues[0]


def test_collect_issues_flags_retired_type_chronicle_shim(tmp_path: Path) -> None:
    removed_field = 'legacy_type'
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        f'Chronicle rows still expose {removed_field} in active execution.\n', encoding='utf-8'
    )
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
        retired_term_policy=_retired_term_policy(),
    )
    assert len(issues) == 1
    assert 'historical_type chronicle shim' in issues[0]


def test_collect_issues_flags_opportunity_telemetry_residue(tmp_path: Path) -> None:
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        'Active runtime still imports di_effect_tooling.repo.opportunity_telemetry.\n',
        encoding='utf-8',
    )
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
        retired_term_policy=_retired_term_policy(),
    )
    assert len(issues) == 1
    assert 'opportunity_telemetry residue' in issues[0]


def test_collect_issues_flags_workflow_telemetry_residue(tmp_path: Path) -> None:
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        'Active code still imports di_effect_tooling.workflow.telemetry.\n', encoding='utf-8'
    )
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
        retired_term_policy=_retired_term_policy(),
    )
    assert len(issues) == 1
    assert 'workflow.telemetry residue' in issues[0]


def test_collect_findings_records_observe_only_term_without_failure(tmp_path: Path) -> None:
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('The pivot registry still owns active routing.\n', encoding='utf-8')

    issues, observations = module._collect_findings(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
        retired_term_policy=_observe_only_policy(),
    )

    assert issues == []
    assert len(observations) == 1
    assert 'observe-only retired term "pivot ontology residue"' in observations[0]
    assert 'subject-native routing' in observations[0]


def test_main_emits_usage_on_help(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        module, '_collect_findings', lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError)
    )

    assert module.main(['--help']) == 0
    captured = capsys.readouterr()
    assert 'Usage: di-effect repo check governance retired-terms [OPTIONS]' in captured.out
    assert module.CHECK_DESCRIPTION in captured.out


def test_allows_historical_context_requires_explicit_context() -> None:
    removed_field = 'legacy_type'
    assert (
        module._allows_historical_context(
            f'Chronicle rows still expose {removed_field} in active execution.',
            policy=_retired_term_policy(),
        )
        is False
    )  # noqa: SLF001


def test_allows_historical_context_accepts_explicit_residue_note() -> None:
    assert (
        module._allows_historical_context(
            'historical residue remains documented for migration only.',
            policy=_retired_term_policy(),
        )
        is True
    )  # noqa: SLF001


def test_collect_issues_allows_retired_term_in_historical_context(tmp_path: Path) -> None:
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('Historical TaskMaster baseline kept for migration note.\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
        retired_term_policy=_retired_term_policy(),
    )
    assert issues == []


def test_collect_issues_passes_without_forbidden_terms(tmp_path: Path) -> None:
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('Control plane remains provider-agnostic in active mode.\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
        retired_term_policy=_retired_term_policy(),
    )
    assert issues == []


def test_collect_issues_allows_historical_filename_tokens(tmp_path: Path) -> None:
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        '[BP-023](bp-023-claim-centric-living-system-blueprint.md): Subject-Transition Kernel Blueprint\n',
        encoding='utf-8',
    )
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
        retired_term_policy=_retired_term_policy(),
    )
    assert issues == []


def test_collect_issues_blocks_sentinel_token_declaration_lines(tmp_path: Path) -> None:
    target = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'runtime'
        / 'checks'
        / 'cli'
        / 'work_tracking'
        / 'provider_contract.py'
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("    'taskmaster',\n", encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/work_tracking/provider_contract.py',
        ),
        retired_term_policy=_retired_term_policy(),
    )
    assert issues == [
        (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/'
            'work_tracking/provider_contract.py:1: forbidden retired term "TaskMaster" in '
            'active scope; use "provider-agnostic work tracking"'
        )
    ]


def test_main_emits_failure_report_when_active_scope_uses_retired_terms(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_findings',
        lambda _root: (
            ['docs/active.md:1: forbidden retired term "TaskMaster" in active scope'],
            [],
        ),
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main([])

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Active-scope retired term',
        issues=['docs/active.md:1: forbidden retired term "TaskMaster" in active scope'],
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Active-scope retired term'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_emits_success_when_active_scope_is_clean(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_collect_findings', lambda _root: ([], []))  # noqa: SLF001

    exit_code = module.main([])

    assert exit_code == 0
    assert messages == ['Active-scope retired term passed.']


def test_main_emits_success_detail_when_observe_only_terms_remain(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_findings',
        lambda _root: (
            [],
            ['docs/active.md:1: observe-only retired term "pivot" in active scope'],
        ),
    )  # noqa: SLF001
    exit_code = module.main([])

    assert exit_code == 0
    assert messages == [
        'Active-scope retired term passed: 1 observe-only retired-term finding remains.'
    ]
