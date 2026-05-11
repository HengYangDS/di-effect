"""Tests for the package-owned var-layout CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.repo.policy.checks.cli.layout.checks as module
import di_effect_tooling.repo.policy.checks.surfaces.layout.var as surface_module
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import assert_failure_report
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_reports
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import patch_declared_check

# ============================================================================
# Tests
# ============================================================================


def _report_module() -> object:
    return SimpleNamespace(main=module.VAR_CHECK)


def _patch_repo_root(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    patch_declared_check(
        monkeypatch,
        module,
        'VAR_CHECK',
        entrypoint_attr='var_main',
        resolve_root=lambda: tmp_path,
    )


def test_main_emits_failure_report_for_unexpected_var_entries(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
    var_root = tmp_path / 'var'
    canonical_name = sorted(surface_module.VAR_POLICY.canonical_dirs)[0]
    var_root.mkdir()
    (var_root / canonical_name).write_text('', encoding='utf-8')
    (var_root / 'alpha').mkdir()
    (var_root / 'zeta').mkdir()

    _patch_repo_root(monkeypatch, tmp_path)

    exit_code = module.var_main([])

    assert exit_code == 1
    expected_issues = sorted(
        [
            f'var/{canonical_name}',
            'var/alpha',
            'var/zeta',
        ]
    )
    assert_failure_report(
        reports,
        _report_module(),
        expected_issues,
        hint=surface_module.render_var_layout_failure_hint(expected_issues),
        issue_title='Unexpected entries',
        require_sections=True,
    )


def test_main_emits_failure_report_for_artifact_root_residue(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
    artifacts_root = tmp_path / 'var' / 'artifacts'
    artifacts_root.mkdir(parents=True)
    (artifacts_root / '.DS_Store').write_text('', encoding='utf-8')
    (artifacts_root / 'rogue').mkdir()

    _patch_repo_root(monkeypatch, tmp_path)

    exit_code = module.var_main([])

    assert exit_code == 1
    issues = ['var/artifacts/.DS_Store', 'var/artifacts/rogue']
    assert_failure_report(
        reports,
        _report_module(),
        issues,
        hint=surface_module.render_var_layout_failure_hint(issues),
        issue_title='Unexpected entries',
    )


def test_main_emits_failure_report_for_reports_and_evidence_root_residue(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
    reports_root = tmp_path / 'var' / 'reports'
    evidence_root = tmp_path / 'var' / 'evidence'
    reports_root.mkdir(parents=True)
    evidence_root.mkdir(parents=True)
    (reports_root / 'rogue.json').write_text('{}', encoding='utf-8')
    (reports_root / 'rogue').mkdir()
    (evidence_root / 'cli_plugins.json').write_text('{}', encoding='utf-8')
    (evidence_root / 'latest.json').write_text('{}', encoding='utf-8')

    _patch_repo_root(monkeypatch, tmp_path)

    exit_code = module.var_main([])

    assert exit_code == 1
    issues = ['var/evidence/cli_plugins.json', 'var/reports/rogue', 'var/reports/rogue.json']
    assert_failure_report(
        reports,
        _report_module(),
        issues,
        hint=surface_module.render_var_layout_failure_hint(issues),
        issue_title='Unexpected entries',
    )


def test_main_emits_failure_report_for_report_singleton_duplicates(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
    reports_system_root = tmp_path / 'var' / 'reports' / 'system'
    reports_system_root.mkdir(parents=True)
    (reports_system_root / 'cli_plugins.json').write_text('{}', encoding='utf-8')
    (reports_system_root / 'cli_plugins_1.json').write_text('{}', encoding='utf-8')

    _patch_repo_root(monkeypatch, tmp_path)

    exit_code = module.var_main([])

    assert exit_code == 1
    issues = ['var/reports/system/cli_plugins_1.json']
    assert_failure_report(
        reports,
        _report_module(),
        issues,
        hint=surface_module.render_var_layout_failure_hint(issues),
        issue_title='Unexpected entries',
    )


def test_main_emits_failure_report_for_unregistered_tools_runtime_subject(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
    tools_root = tmp_path / 'var' / 'tools'
    tools_root.mkdir(parents=True)
    (tools_root / 'control_plane').mkdir()
    (tools_root / 'mcp').mkdir()
    (tools_root / 'agents').mkdir()
    (tools_root / 'notes.txt').write_text('', encoding='utf-8')

    _patch_repo_root(monkeypatch, tmp_path)

    exit_code = module.var_main([])

    assert exit_code == 1
    issues = ['var/tools/agents', 'var/tools/notes.txt']
    assert_failure_report(
        reports,
        _report_module(),
        issues,
        hint=surface_module.render_var_layout_failure_hint(issues),
        issue_title='Unexpected entries',
    )


def test_failure_hint_targets_noncanonical_var_venv_alias() -> None:
    assert surface_module.render_var_layout_failure_hint(['var/venv']) == (
        '`var/venv/` is a noncanonical singular alias. Repo-local virtualenvs belong under '
        '`var/venvs/`; keep var/ top-level limited to registered artifact classes plus '
        'explicit runtime-subject projections (system/, tools/) and run '
        '`di-effect repo normalize layout-state-var --apply` to move the '
        'alias into the canonical tree'
    )


def test_failure_hint_targets_retired_agents_runtime_projection() -> None:
    assert surface_module.render_var_layout_failure_hint(['var/tools/agents']) == (
        '`var/tools/agents/` is a retired control-plane runtime projection. Current '
        'control-plane state belongs under `var/tools/control_plane/`; keep `var/tools/` '
        'limited to registered runtime subjects and run '
        '`di-effect repo normalize layout-state-var --apply` to quarantine retired projections'
    )


def test_main_emits_success_when_var_layout_is_clean(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)
    (tmp_path / 'var' / 'artifacts').mkdir(parents=True)
    (tmp_path / 'var' / 'artifacts' / 'coordination').mkdir()
    (tmp_path / 'var' / 'reports' / 'system').mkdir(parents=True)
    (tmp_path / 'var' / 'evidence').mkdir(parents=True)
    (tmp_path / 'var' / 'evidence' / 'latest.json').write_text('{}', encoding='utf-8')

    _patch_repo_root(monkeypatch, tmp_path)

    exit_code = module.var_main([])

    assert exit_code == 0
    assert messages == ['Var layout passed.']
