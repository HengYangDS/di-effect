"""Tests for the OpenSpec live-spec diff guard."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.openspec_spec.cli.checks.live_spec_diff as module
from tests._openspec_command_fixtures import _disable_reexec

# ============================================================================
# Tests
# ============================================================================


def test_removed_scenario_rows_tracks_live_spec_paths() -> None:
    diff = 'diff --git a/openspec/specs/kernel/spec.md b/openspec/specs/kernel/spec.md\n+++ b/openspec/specs/kernel/spec.md\n-#### Scenario: old behavior remains explicit\n+#### Scenario: new behavior is added'

    assert module.removed_scenario_rows(diff) == (
        ('openspec/specs/kernel/spec.md', 'old behavior remains explicit'),
    )


def test_collect_live_spec_diff_issues_requires_explicit_delta(tmp_path: Path) -> None:
    issues = module.collect_live_spec_diff_issues(
        tmp_path,
        diff_text='+++ b/openspec/specs/kernel/spec.md\n-#### Scenario: old behavior remains explicit',
        delta_texts=('## MODIFIED Requirements\n',),
    )

    assert issues == (
        'openspec/specs/kernel/spec.md removed `old behavior remains explicit` without '
        '`## REMOVED Requirements` or `## RENAMED Requirements` delta or '
        '`- FROM Scenario:` / `- TO Scenario:` rename markers',
    )


def test_collect_live_spec_diff_issues_requires_matching_delta_scope(tmp_path: Path) -> None:
    issues = module.collect_live_spec_diff_issues(
        tmp_path,
        diff_text='diff --git a/openspec/specs/kernel/spec.md b/openspec/specs/kernel/spec.md',
        changed_paths=(
            'openspec/specs/kernel/spec.md',
            'openspec/changes/archive/2026-05-22-demo/specs/other/spec.md',
        ),
    )

    assert issues == (
        'openspec/specs/kernel/spec.md changed without matching delta spec '
        '`openspec/changes/*/specs/kernel/spec.md`',
    )


def test_collect_live_spec_diff_issues_allows_rendered_prose_equivalent_link_changes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    current = tmp_path / 'openspec/specs/kernel/spec.md'
    current.parent.mkdir(parents=True)
    current.write_text(
        '- GIVEN [tool][implementation-kernel-tool] runs inside `di-effect policy run`\n'
        '\n'
        '[implementation-kernel-tool]: ../../../packages/tool.py\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(module, '_base_ref', lambda _root: 'dev')
    monkeypatch.setattr(
        module,
        'git_show_text',
        lambda _root, _ref, _path: (
            '- GIVEN [tool][ref-1] runs inside `di-effect policy run`\n'
            '\n'
            '[ref-1]: ../../../packages/tool.py\n'
        ),
    )

    issues = module.collect_live_spec_diff_issues(
        tmp_path,
        diff_text='diff --git a/openspec/specs/kernel/spec.md b/openspec/specs/kernel/spec.md',
        changed_paths=('openspec/specs/kernel/spec.md',),
    )

    assert issues == ()


def test_collect_live_spec_diff_issues_allows_matching_delta_scope(tmp_path: Path) -> None:
    issues = module.collect_live_spec_diff_issues(
        tmp_path,
        diff_text='diff --git a/openspec/specs/kernel/spec.md b/openspec/specs/kernel/spec.md',
        changed_paths=(
            'openspec/specs/kernel/spec.md',
            'openspec/changes/archive/2026-05-22-demo/specs/kernel/spec.md',
        ),
    )

    assert issues == ()


def test_collect_live_spec_diff_issues_allows_removed_delta(tmp_path: Path) -> None:
    issues = module.collect_live_spec_diff_issues(
        tmp_path,
        diff_text='+++ b/openspec/specs/kernel/spec.md\n-#### Scenario: old behavior remains explicit',
        delta_texts=('## REMOVED Requirements\n',),
    )

    assert issues == ()


def test_collect_live_spec_diff_issues_allows_scenario_rename_markers(tmp_path: Path) -> None:
    issues = module.collect_live_spec_diff_issues(
        tmp_path,
        diff_text='+++ b/openspec/specs/kernel/spec.md\n-#### Scenario: old behavior remains explicit',
        delta_texts=(
            '## MODIFIED Requirements\n\n'
            '### Requirement: Demo\nThe system MUST keep scenario heading renames explicit.\n\n'
            '#### Scenario: new behavior remains explicit\n'
            '- FROM Scenario: old behavior remains explicit\n'
            '- TO Scenario: new behavior remains explicit\n',
        ),
    )

    assert issues == ()


def test_collect_live_spec_diff_issues_ignores_inline_marker_mentions(tmp_path: Path) -> None:
    issues = module.collect_live_spec_diff_issues(
        tmp_path,
        diff_text='+++ b/openspec/specs/kernel/spec.md\n-#### Scenario: old behavior remains explicit',
        delta_texts=('Out of scope: `## REMOVED Requirements` marker mentions are not deltas.\n',),
    )

    assert issues == (
        'openspec/specs/kernel/spec.md removed `old behavior remains explicit` without '
        '`## REMOVED Requirements` or `## RENAMED Requirements` delta or '
        '`- FROM Scenario:` / `- TO Scenario:` rename markers',
    )


def test_changed_delta_texts_reads_delta_specs_only(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    proposal = tmp_path / 'openspec/changes/demo/proposal.md'
    delta = tmp_path / 'openspec/changes/demo/specs/kernel/spec.md'
    proposal.parent.mkdir(parents=True)
    delta.parent.mkdir(parents=True)
    proposal.write_text('## REMOVED Requirements\n', encoding='utf-8')
    delta.write_text('## MODIFIED Requirements\n', encoding='utf-8')
    monkeypatch.setattr(
        module,
        '_changed_paths',
        lambda _root: (
            'openspec/changes/demo/proposal.md',
            'openspec/changes/demo/specs/kernel/spec.md',
        ),
    )

    assert module._changed_delta_texts(tmp_path) == ('## MODIFIED Requirements\n',)  # noqa: SLF001


def test_live_spec_diff_main_passes_when_no_live_specs_changed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_changed_paths', lambda _root: ())
    monkeypatch.setattr(
        module,
        'collect_live_spec_diff_issues',
        lambda _root, *, changed_paths: (),
    )
    _disable_reexec(monkeypatch, module)

    assert module.main([]) == 0
