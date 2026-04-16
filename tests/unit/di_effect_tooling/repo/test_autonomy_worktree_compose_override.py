"""Tests for di_effect_tooling.repo.autonomy_worktree_compose_override."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.autonomy_worktree_compose_override as module

# ============================================================================
# Tests
# ============================================================================


def test_build_linked_worktree_compose_override_returns_none_for_primary_checkout(tmp_path: Path):
    (tmp_path / '.git').mkdir()

    assert module.build_linked_worktree_compose_override(tmp_path) is None


def test_build_linked_worktree_compose_override_mounts_worktree_and_primary_checkout_runtime_paths(
    tmp_path: Path,
):
    primary_root = tmp_path / 'primary'
    worktree_root = tmp_path / 'task-ci'
    git_pointer = primary_root / '.git' / 'worktrees' / 'task-ci'
    common_git_dir = primary_root / '.git'
    primary_root.mkdir(parents=True)
    common_git_dir.mkdir(parents=True)
    (primary_root / 'var').mkdir(parents=True)
    git_pointer.mkdir(parents=True)
    worktree_root.mkdir(parents=True)
    (worktree_root / '.git').write_text(
        'gitdir: {0}\n'.format(git_pointer.as_posix()),
        encoding='utf-8',
    )
    (git_pointer / 'commondir').write_text('../..\n', encoding='utf-8')

    payload = module.build_linked_worktree_compose_override(worktree_root)

    assert payload is not None
    assert 'services:' in payload
    assert '      - {0}:{0}'.format(worktree_root.resolve().as_posix()) in payload
    assert '      - {0}:{0}'.format(primary_root.resolve().as_posix()) in payload
    assert '  gate-ci:' in payload


def test_prepare_linked_worktree_compose_override_writes_and_cleans_output(tmp_path: Path):
    primary_root = tmp_path / 'primary'
    worktree_root = tmp_path / 'task-ci'
    git_pointer = primary_root / '.git' / 'worktrees' / 'task-ci'
    common_git_dir = primary_root / '.git'
    override_path = tmp_path / 'var' / 'compose.override.yml'
    primary_root.mkdir(parents=True)
    common_git_dir.mkdir(parents=True)
    git_pointer.mkdir(parents=True)
    worktree_root.mkdir(parents=True)
    (worktree_root / '.git').write_text(
        'gitdir: {0}\n'.format(git_pointer.as_posix()),
        encoding='utf-8',
    )
    (git_pointer / 'commondir').write_text('../..\n', encoding='utf-8')

    written = module.prepare_linked_worktree_compose_override(worktree_root, override_path)

    assert written == override_path
    assert override_path.is_file()

    (worktree_root / '.git').unlink()
    (worktree_root / '.git').mkdir()

    cleaned = module.prepare_linked_worktree_compose_override(worktree_root, override_path)

    assert cleaned is None
    assert not override_path.exists()
