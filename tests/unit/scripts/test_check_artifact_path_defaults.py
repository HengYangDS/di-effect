"""Tests for scripts.checks.check_artifact_path_defaults."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_artifact_path_defaults as module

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


def test_check_targets_flags_missing_required_import(tmp_path: Path):
    _write(
        tmp_path / 'scripts' / 'maintenance' / 'manage_temporal_runtime.py',
        'REPORT = AUTONOMY_TEMPORAL_RUNTIME_REPORT_JSON\n',
    )
    for rel in module._AUTONOMY_TARGETS:  # noqa: SLF001
        path = tmp_path / rel
        if path.exists():
            continue
        _write(path, 'from di_effect_tooling.repo.autonomy_defaults import X\n')
    for rel in module._OPPORTUNITY_TARGETS:  # noqa: SLF001
        _write(tmp_path / rel, 'from di_effect_tooling.repo.opportunity_defaults import X\n')
    for rel in module._MIXED_TARGETS:  # noqa: SLF001
        _write(
            tmp_path / rel,
            'from di_effect_tooling.repo.autonomy_defaults import X\n'
            'from di_effect_tooling.repo.opportunity_defaults import Y\n',
        )
    issues = module._check_targets(tmp_path)  # noqa: SLF001
    assert (
        'missing_required_import:di_effect_tooling.repo.autonomy_defaults:'
        'scripts/maintenance/manage_temporal_runtime.py'
    ) in issues


def test_check_targets_flags_forbidden_autonomy_literal(tmp_path: Path):
    for rel in module._AUTONOMY_TARGETS:  # noqa: SLF001
        text = 'from di_effect_tooling.repo.autonomy_defaults import X\n'
        if rel.endswith('manage_temporal_runtime.py'):
            text += "report_path='var/artifacts/autonomy/temporal_runtime_report.json'\n"
        _write(tmp_path / rel, text)
    for rel in module._OPPORTUNITY_TARGETS:  # noqa: SLF001
        _write(tmp_path / rel, 'from di_effect_tooling.repo.opportunity_defaults import X\n')
    for rel in module._MIXED_TARGETS:  # noqa: SLF001
        _write(
            tmp_path / rel,
            'from di_effect_tooling.repo.autonomy_defaults import X\n'
            'from di_effect_tooling.repo.opportunity_defaults import Y\n',
        )
    issues = module._check_targets(tmp_path)  # noqa: SLF001
    assert (
        'forbidden_artifact_literal:var/artifacts/autonomy/:'
        'scripts/maintenance/manage_temporal_runtime.py'
    ) in issues


def test_check_targets_flags_forbidden_opportunity_literal(tmp_path: Path):
    for rel in module._AUTONOMY_TARGETS:  # noqa: SLF001
        _write(tmp_path / rel, 'from di_effect_tooling.repo.autonomy_defaults import X\n')
    for rel in module._OPPORTUNITY_TARGETS:  # noqa: SLF001
        text = 'from di_effect_tooling.repo.opportunity_defaults import X\n'
        if rel.endswith('run_agentic_workflow.py'):
            text += "'var/artifacts/refactor/opportunity_tasks.gitlab_runtime.json'\n"
        _write(tmp_path / rel, text)
    for rel in module._MIXED_TARGETS:  # noqa: SLF001
        _write(
            tmp_path / rel,
            'from di_effect_tooling.repo.autonomy_defaults import X\n'
            'from di_effect_tooling.repo.opportunity_defaults import Y\n',
        )
    issues = module._check_targets(tmp_path)  # noqa: SLF001
    assert (
        'forbidden_artifact_literal:var/artifacts/refactor/:scripts/run/run_agentic_workflow.py'
        in issues
    )


def test_check_targets_passes_for_compliant_files(tmp_path: Path):
    for rel in module._AUTONOMY_TARGETS:  # noqa: SLF001
        _write(tmp_path / rel, 'from di_effect_tooling.repo.autonomy_defaults import X\n')
    for rel in module._OPPORTUNITY_TARGETS:  # noqa: SLF001
        _write(tmp_path / rel, 'from di_effect_tooling.repo.opportunity_defaults import X\n')
    for rel in module._MIXED_TARGETS:  # noqa: SLF001
        _write(
            tmp_path / rel,
            'from di_effect_tooling.repo.autonomy_defaults import X\n'
            'from di_effect_tooling.repo.opportunity_defaults import Y\n',
        )
    issues = module._check_targets(tmp_path)  # noqa: SLF001
    assert issues == []


def test_main_emits_failure_report_for_artifact_path_default_violations(
    monkeypatch, tmp_path: Path
):
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_check_targets',
        lambda _root: ['missing_required_import:di_effect_tooling.repo.autonomy_defaults:demo.py'],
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
        'Artifact path defaults',
        issues=['missing_required_import:di_effect_tooling.repo.autonomy_defaults:demo.py'],
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Artifact path defaults'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_emits_success_when_artifact_path_defaults_are_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_check_targets', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Artifact path defaults passed.']
