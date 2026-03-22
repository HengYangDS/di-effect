"""Tests for scripts.checks.check_artifact_path_defaults."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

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
