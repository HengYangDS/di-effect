"""Tests for scripts.checks.check_legacy_selector_residue."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_legacy_selector_residue as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_reports_missing_target_file(tmp_path: Path):
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('scripts/maintenance/run_single_agent_orchestrator.py',),
    )
    assert len(issues) == 1
    assert 'missing target file' in issues[0]


def test_collect_issues_detects_legacy_tokens(tmp_path: Path):
    target = tmp_path / 'scripts/maintenance/run_single_agent_orchestrator.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("--phase scout\n", encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('scripts/maintenance/run_single_agent_orchestrator.py',),
    )
    assert len(issues) == 1
    assert '--phase' in issues[0]


def test_collect_issues_accepts_stage_selector_surface(tmp_path: Path):
    target = tmp_path / 'scripts/maintenance/run_single_agent_orchestrator.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("--stage scout\n", encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('scripts/maintenance/run_single_agent_orchestrator.py',),
    )
    assert issues == []

