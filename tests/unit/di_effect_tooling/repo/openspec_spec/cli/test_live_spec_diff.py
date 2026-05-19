"""Tests for the OpenSpec live-spec diff guard."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.openspec_spec.cli.checks.live_spec_diff as module
from tests._openspec_command_support import _disable_reexec

# ============================================================================
# Tests
# ============================================================================


def test_removed_scenario_rows_tracks_live_spec_paths() -> None:
    diff = '\n'.join(
        (
            'diff --git a/openspec/specs/kernel/spec.md b/openspec/specs/kernel/spec.md',
            '+++ b/openspec/specs/kernel/spec.md',
            '-#### Scenario: old behavior remains explicit',
            '+#### Scenario: new behavior is added',
        )
    )

    assert module.removed_scenario_rows(diff) == (
        ('openspec/specs/kernel/spec.md', 'old behavior remains explicit'),
    )


def test_collect_live_spec_diff_issues_requires_explicit_delta(tmp_path: Path) -> None:
    issues = module.collect_live_spec_diff_issues(
        tmp_path,
        diff_text='\n'.join(
            (
                '+++ b/openspec/specs/kernel/spec.md',
                '-#### Scenario: old behavior remains explicit',
            )
        ),
        delta_texts=('## MODIFIED Requirements\n',),
    )

    assert issues == (
        'openspec/specs/kernel/spec.md removed `old behavior remains explicit` without '
        '`## REMOVED Requirements` or `## RENAMED Requirements` delta',
    )


def test_collect_live_spec_diff_issues_allows_removed_delta(tmp_path: Path) -> None:
    issues = module.collect_live_spec_diff_issues(
        tmp_path,
        diff_text='\n'.join(
            (
                '+++ b/openspec/specs/kernel/spec.md',
                '-#### Scenario: old behavior remains explicit',
            )
        ),
        delta_texts=('## REMOVED Requirements\n',),
    )

    assert issues == ()


def test_live_spec_diff_main_passes_when_no_live_specs_changed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_changed_live_spec_paths', lambda _root: ())
    monkeypatch.setattr(module, 'collect_live_spec_diff_issues', lambda _root: ())
    _disable_reexec(monkeypatch, module)

    assert module.main([]) == 0
