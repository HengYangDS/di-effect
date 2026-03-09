"""Tests for scripts.checks.check_opaque_stage_markers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_opaque_stage_markers as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_reports_missing_target_file(tmp_path: Path):
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/ssot/guides/reference/runbooks/10_GOVERNANCE_ROLLOUT_AND_CLOSURE.md',),
    )
    assert len(issues) == 1
    assert 'missing target file' in issues[0]


def test_collect_issues_detects_p_style_stage_markers(tmp_path: Path):
    target = tmp_path / 'docs/ssot/guides/reference/runbooks/10_GOVERNANCE_ROLLOUT_AND_CLOSURE.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('Run P1-01 and then close after P2 lock.\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/ssot/guides/reference/runbooks/10_GOVERNANCE_ROLLOUT_AND_CLOSURE.md',),
    )
    assert len(issues) == 2
    assert 'P1-01' in issues[0] or 'P1-01' in issues[1]
    assert 'P2' in issues[0] or 'P2' in issues[1]


def test_collect_issues_accepts_semantic_stage_markers(tmp_path: Path):
    target = tmp_path / 'docs/ssot/guides/reference/runbooks/10_GOVERNANCE_ROLLOUT_AND_CLOSURE.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('Run BI-01 and move to boundary_hardening stage.\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/ssot/guides/reference/runbooks/10_GOVERNANCE_ROLLOUT_AND_CLOSURE.md',),
    )
    assert issues == []

