"""Tests for scripts.checks.check_temporal_domain_boundaries."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_temporal_domain_boundaries as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> None:
    """Write UTF-8 fixture content."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_check_forbidden_paths_flags_compatibility_residue(tmp_path: Path):
    (tmp_path / 'packages' / 'di-effect-tooling' / 'src' / 'di_effect_tooling' / 'autonomy').mkdir(
        parents=True
    )
    issues = module._check_forbidden_paths(tmp_path)  # noqa: SLF001
    assert (
        'forbidden_path_present:packages/di-effect-tooling/src/di_effect_tooling/autonomy' in issues
    )


def test_check_forbidden_import_tokens_flags_removed_namespace(tmp_path: Path):
    _write(
        tmp_path / 'scripts' / 'maintenance' / 'sample.py',
        'from di_effect_tooling.autonomy.temporal import contracts\n',
    )
    issues = module._check_forbidden_import_tokens(tmp_path)  # noqa: SLF001
    assert (
        'forbidden_import_token:di_effect_tooling.autonomy.temporal:scripts/maintenance/sample.py'
        in issues
    )


def test_check_required_domain_tokens_flags_missing_binding(tmp_path: Path):
    _write(
        tmp_path / 'scripts' / 'maintenance' / 'manage_temporal_schedules.py',
        '# missing domain import token\n',
    )
    _write(
        tmp_path / 'scripts' / 'maintenance' / 'run_temporal_worker.py',
        'import di_effect_orchestration.temporal_autonomy\n',
    )
    _write(
        tmp_path / 'scripts' / 'maintenance' / 'manage_temporal_runtime.py',
        'import di_effect_governance.temporal_namespace\n',
    )
    issues = module._check_required_domain_tokens(tmp_path)  # noqa: SLF001
    assert (
        'missing_required_domain_token:di_effect_orchestration.temporal_autonomy:'
        'scripts/maintenance/manage_temporal_schedules.py'
    ) in issues


def test_collect_issues_passes_for_expected_temporal_domain_layout(tmp_path: Path):
    _write(
        tmp_path / 'scripts' / 'maintenance' / 'manage_temporal_schedules.py',
        'import di_effect_orchestration.temporal_autonomy\n',
    )
    _write(
        tmp_path / 'scripts' / 'maintenance' / 'run_temporal_worker.py',
        'import di_effect_orchestration.temporal_autonomy\n',
    )
    _write(
        tmp_path / 'scripts' / 'maintenance' / 'manage_temporal_runtime.py',
        'import di_effect_governance.temporal_namespace\n',
    )
    issues = module._collect_issues(tmp_path)  # noqa: SLF001
    assert issues == []


def test_main_emits_failure_report_when_temporal_domain_issues_are_found(
    monkeypatch, tmp_path: Path
):
    reports = []
    issues = ['forbidden_path_present:packages/di-effect-tooling/src/di_effect_tooling/autonomy']
    hint = (
        'bind Temporal scripts to orchestration/governance domain modules and remove '
        'compatibility residue'
    )
    report_sections = reporting_module._check_failure_sections(  # noqa: SLF001
        issues=issues,
        hint=hint,
    )

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_issues', lambda root: issues)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Temporal domain boundaries',
                issues=issues,
                hint=hint,
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'Temporal domain boundaries',
                'report_sections': report_sections,
            },
        )
    ]


def test_main_emits_success_when_temporal_domain_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_collect_issues', lambda root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Temporal domain boundaries passed.']
