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


def test_collect_live_spec_diff_issues_reports_archived_modified_requirement_missing_from_live(
    tmp_path: Path,
) -> None:
    live = tmp_path / 'openspec/specs/kernel/spec.md'
    live.parent.mkdir(parents=True)
    live.write_text(
        '# Spec\n\n## Purpose\n\nx\n\n## Requirements\n\n'
        '### Requirement: Existing\nThe system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n',
        encoding='utf-8',
    )
    delta_path = 'openspec/changes/archive/2026-05-22-demo/specs/kernel/spec.md'
    delta = tmp_path / delta_path
    delta.parent.mkdir(parents=True)
    delta.write_text(
        '# Delta\n\n## MODIFIED Requirements\n\n'
        '### Requirement: Missing\nThe system MUST keep archived deltas aligned.\n\n'
        '#### Scenario: Missing\n- GIVEN x\n- WHEN y\n- THEN z\n',
        encoding='utf-8',
    )

    issues = module.collect_live_spec_diff_issues(
        tmp_path,
        diff_text='',
        changed_paths=(delta_path,),
    )

    assert issues == (
        'openspec/changes/archive/2026-05-22-demo/specs/kernel/spec.md MODIFIED Requirements '
        'requirement `Missing` is missing from live spec `openspec/specs/kernel/spec.md`',
    )


def test_collect_live_spec_diff_issues_reports_archived_removed_requirement_still_live(
    tmp_path: Path,
) -> None:
    live = tmp_path / 'openspec/specs/kernel/spec.md'
    live.parent.mkdir(parents=True)
    live.write_text(
        '# Spec\n\n## Purpose\n\nx\n\n## Requirements\n\n'
        '### Requirement: Existing\nThe system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n',
        encoding='utf-8',
    )
    delta_path = 'openspec/changes/archive/2026-05-22-demo/specs/kernel/spec.md'
    delta = tmp_path / delta_path
    delta.parent.mkdir(parents=True)
    delta.write_text(
        '# Delta\n\n## REMOVED Requirements\n\n'
        '### Requirement: Existing\nThe system MUST remove behavior.\n',
        encoding='utf-8',
    )

    issues = module.collect_live_spec_diff_issues(
        tmp_path,
        diff_text='',
        changed_paths=(delta_path,),
    )

    assert issues == (
        'openspec/changes/archive/2026-05-22-demo/specs/kernel/spec.md REMOVED Requirements '
        'requirement `Existing` still exists in live spec `openspec/specs/kernel/spec.md`',
    )


def test_collect_live_spec_diff_issues_accepts_archived_renamed_requirement_target(
    tmp_path: Path,
) -> None:
    live = tmp_path / 'openspec/specs/kernel/spec.md'
    live.parent.mkdir(parents=True)
    live.write_text(
        '# Spec\n\n## Purpose\n\nx\n\n## Requirements\n\n'
        '### Requirement: New Name\nThe system MUST keep behavior.\n\n'
        '#### Scenario: Existing\n- GIVEN x\n- WHEN y\n- THEN z\n',
        encoding='utf-8',
    )
    delta_path = 'openspec/changes/archive/2026-05-22-demo/specs/kernel/spec.md'
    delta = tmp_path / delta_path
    delta.parent.mkdir(parents=True)
    delta.write_text(
        '# Delta\n\n## RENAMED Requirements\n\n'
        '### Requirement: Old Name\n- FROM: Old Name\n- TO: New Name\n',
        encoding='utf-8',
    )

    issues = module.collect_live_spec_diff_issues(
        tmp_path,
        diff_text='',
        changed_paths=(delta_path,),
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


def test_base_ref_skips_primary_dev_upstream(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'git_head_branch', lambda _root: 'dev')
    monkeypatch.setattr(module, 'resolve_upstream', lambda _root: 'origin/dev')

    assert module._base_ref(tmp_path) == ''  # noqa: SLF001


def test_base_ref_uses_dev_for_task_branch_without_upstream(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'git_head_branch', lambda _root: 'task/demo')
    monkeypatch.setattr(module, 'resolve_upstream', lambda _root: '')

    assert module._base_ref(tmp_path) == 'dev'  # noqa: SLF001


def test_live_spec_diff_main_passes_when_no_live_specs_changed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_changed_paths', lambda _root: ())
    monkeypatch.setattr(
        module,
        'collect_live_spec_diff_issues',
        lambda _root, *, changed_paths, check_archive_delta_consistency: (),
    )
    _disable_reexec(monkeypatch, module)

    assert module.main([]) == 0


def test_live_spec_diff_main_fails_for_archive_delta_issue_without_live_spec_change(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reports = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        '_changed_paths',
        lambda _root: ('openspec/changes/archive/2026-05-22-demo/specs/kernel/spec.md',),
    )
    monkeypatch.setattr(module, 'git_head_branch', lambda _root: 'task/demo')
    monkeypatch.setattr(
        module,
        'collect_live_spec_diff_issues',
        lambda _root, *, changed_paths, check_archive_delta_consistency: 'archive delta issue',
    )
    monkeypatch.setattr(module, 'emit_report', lambda report, **kwargs: reports.append(report))
    _disable_reexec(monkeypatch, module)

    assert module.main([]) == 1
    assert reports


def test_live_spec_diff_main_skips_archive_consistency_outside_task_branch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'git_head_branch', lambda _root: 'dev')
    monkeypatch.setattr(
        module,
        '_changed_paths',
        lambda _root: ('openspec/changes/archive/2026-05-22-demo/specs/kernel/spec.md',),
    )
    monkeypatch.setattr(
        module,
        'collect_live_spec_diff_issues',
        lambda _root, *, changed_paths, check_archive_delta_consistency: (
            calls.append(check_archive_delta_consistency) or ()
        ),
    )
    _disable_reexec(monkeypatch, module)

    assert module.main([]) == 0
    assert calls == [False]
