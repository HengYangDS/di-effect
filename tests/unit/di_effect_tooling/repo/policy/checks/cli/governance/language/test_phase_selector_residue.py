"""Tests for di_effect_tooling.repo.policy.checks.cli.governance.language.phase_selector_residue."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.cli.governance.language.phase_selector_residue as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_reports_missing_target_file(tmp_path: Path) -> None:
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent',
        ),
    )
    assert len(issues) == 1
    assert 'missing target path' in issues[0]


def test_collect_issues_detects_phase_selector_tokens(tmp_path: Path) -> None:
    target = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'autonomy'
        / 'runtime'
        / 'single_agent'
        / '__main__.py'
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('--phase scout\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent',
        ),
    )
    assert len(issues) == 1
    assert '--phase' in issues[0]


def test_collect_issues_accepts_stage_selector_surface(tmp_path: Path) -> None:
    target = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'autonomy'
        / 'runtime'
        / 'single_agent'
        / '__main__.py'
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('--stage scout\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/autonomy/runtime/single_agent',
        ),
    )
    assert issues == []


def test_collect_issues_scans_package_targets(tmp_path: Path) -> None:
    target = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'temporal_runtime'
        / 'governance_cycle'
        / '__main__.py'
    )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('--cycle-phase weekly\n', encoding='utf-8')

    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=(
            'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/governance_cycle',
        ),
    )

    assert len(issues) == 1
    assert (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/temporal_runtime/governance_cycle/__main__.py'
        in issues[0]
    )
    assert '--cycle-phase' in issues[0]
