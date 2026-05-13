"""Tests for OpenSpec workspace consistency owner."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.openspec_change.surface.workspace_consistency as workspace_consistency_module

# ============================================================================
# Tests
# ============================================================================


def test_read_workspace_consistency_reports_duplicate_active_and_archived_slugs(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / 'openspec' / 'changes' / 'demo').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'openspec' / 'changes' / 'archive' / '2026-03-30-demo').mkdir(
        parents=True,
        exist_ok=True,
    )
    monkeypatch.setattr(
        workspace_consistency_module,
        'git_changed_files',
        lambda *_a, **_kw: [],
    )

    result = workspace_consistency_module.read_openspec_workspace_consistency(tmp_path)

    assert result.active_change_dirs == ('openspec/changes/demo',)
    assert result.archived_change_dirs == ('openspec/changes/archive/2026-03-30-demo',)
    assert result.has_duplicate_lifecycle_slugs is True
    assert result.duplicate_lifecycle_slugs[0].slug == 'demo'
    assert result.duplicate_lifecycle_slugs[0].active_path == 'openspec/changes/demo/'
    assert (
        result.duplicate_lifecycle_slugs[0].archived_path
        == 'openspec/changes/archive/2026-03-30-demo/'
    )


def test_read_workspace_consistency_tracks_post_archive_pending_paths(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = []

    def fake_git_changed_files(*_args: object, **kwargs: object) -> object:
        calls.append(kwargs)
        return [
            'openspec/changes/archive/2026-03-30-demo/proposal.md',
            'openspec/changes/archive/2026-03-30-demo/specs/openspec-validation/spec.md',
            'openspec/changes/README.md',
            'docs/README.md',
        ]

    monkeypatch.setattr(
        workspace_consistency_module,
        'git_changed_files',
        fake_git_changed_files,
    )

    result = workspace_consistency_module.read_openspec_workspace_consistency(tmp_path)

    assert calls == [{'include_untracked': True, 'allow_bound_scope': False}]
    assert result.active_change_dirs == ()
    assert result.pending_lifecycle_paths == (
        'openspec/changes/archive/2026-03-30-demo/proposal.md',
        'openspec/changes/archive/2026-03-30-demo/specs/openspec-validation/spec.md',
    )
    assert result.has_pending_lifecycle_mutations is True
    assert result.is_post_archive_closeout_pending is True


def test_read_workspace_consistency_does_not_bind_changed_scope_for_pending_paths(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def fake_git_changed_files(*_args: object, **kwargs: object) -> object:
        if kwargs.get('allow_bound_scope') is not False:
            return ['openspec/changes/archive/2026-03-30-demo/proposal.md']
        return []

    monkeypatch.setattr(
        workspace_consistency_module,
        'git_changed_files',
        fake_git_changed_files,
    )

    result = workspace_consistency_module.read_openspec_workspace_consistency(tmp_path)

    assert result.pending_lifecycle_paths == ()
    assert result.has_pending_lifecycle_mutations is False
    assert result.is_post_archive_closeout_pending is False


def test_read_workspace_consistency_ignores_control_paths_when_pending_changes_exist(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        workspace_consistency_module,
        'git_changed_files',
        lambda *_a, **_kw: [
            'openspec/changes/README.md',
            'openspec/changes/template.md',
            'openspec/changes/archive/README.md',
        ],
    )

    result = workspace_consistency_module.read_openspec_workspace_consistency(tmp_path)

    assert result.pending_lifecycle_paths == ()
    assert result.is_post_archive_closeout_pending is False
