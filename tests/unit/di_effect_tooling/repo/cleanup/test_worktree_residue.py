"""Tests for conservative worktree-residue cleanup."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_tooling.repo.cleanup import worktree_residue as module
from tests._factories import write_text_fixture

# ============================================================================
# Tests
# ============================================================================


def test_worktree_residue_audit_classifies_registered_git_and_empty_siblings(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    primary_root = tmp_path / 'repo'
    task_root = tmp_path / 'repo-task-active'
    empty_residue = tmp_path / 'repo-task-old'
    git_residue = tmp_path / 'repo-task-git'
    nonempty_residue = tmp_path / 'repo-task-data'
    primary_root.mkdir()
    task_root.mkdir()
    empty_residue.mkdir()
    (git_residue / '.git').mkdir(parents=True)
    write_text_fixture(nonempty_residue / 'payload.txt', 'data\n')
    monkeypatch.setattr(module, 'list_process_snapshot', list)

    def _git_command(root: Path, args: object) -> str:
        if tuple(args) == ('worktree', 'list', '--porcelain'):
            return (
                'worktree {}\n'
                'HEAD 820cbddaa111\n'
                'branch refs/heads/dev\n'
                '\n'
                'worktree {}\n'
                'HEAD 123456789abc\n'
                'branch refs/heads/task/demo\n'
                '\n'
            ).format(primary_root.as_posix(), task_root.as_posix())
        return ''

    monkeypatch.setattr(module, '_git_command', _git_command)

    result = module.inspect_worktree_residue(primary_root)

    entries = {entry.path: entry for entry in result.entries}
    assert entries[primary_root.resolve()].classification == 'protected'
    assert entries[task_root.resolve()].branch == 'task/demo'
    assert entries[empty_residue.resolve()].classification == 'safe_to_delete'
    assert entries[git_residue.resolve()].classification == 'review'
    assert entries[git_residue.resolve()].reason == 'unregistered_git_directory'
    assert entries[nonempty_residue.resolve()].classification == 'review'
    assert result.safe_to_delete_count == 1
    assert result.to_dict()['policy']['removes_registered_worktrees'] is False


def test_worktree_residue_apply_removes_only_empty_non_git_siblings(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    primary_root = tmp_path / 'repo'
    primary_root.mkdir()
    empty_residue = tmp_path / 'repo-empty'
    git_residue = tmp_path / 'repo-git'
    nonempty_residue = tmp_path / 'repo-data'
    empty_residue.mkdir()
    (git_residue / '.git').mkdir(parents=True)
    write_text_fixture(nonempty_residue / 'payload.txt', 'data\n')
    monkeypatch.setattr(module, 'list_process_snapshot', list)
    monkeypatch.setattr(
        module,
        '_git_command',
        lambda _root, _args: 'worktree {}\nbranch refs/heads/dev\n\n'.format(
            primary_root.as_posix()
        ),
    )

    result = module.run_worktree_residue_cleanup(primary_root, apply=True)

    assert result.exit_code == 0
    assert empty_residue.exists() is False
    assert git_residue.is_dir()
    assert nonempty_residue.is_dir()
    assert result.removed_paths == (empty_residue.resolve(),)


def test_worktree_residue_process_reference_blocks_empty_sibling_deletion(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    primary_root = tmp_path / 'repo'
    primary_root.mkdir()
    empty_residue = tmp_path / 'repo-empty'
    empty_residue.mkdir()
    monkeypatch.setattr(
        module,
        'list_process_snapshot',
        lambda: [(123, 'python worker.py {}'.format(empty_residue.resolve().as_posix()))],
    )
    monkeypatch.setattr(
        module,
        '_git_command',
        lambda _root, _args: 'worktree {}\nbranch refs/heads/dev\n\n'.format(
            primary_root.as_posix()
        ),
    )

    result = module.run_worktree_residue_cleanup(primary_root, apply=True)
    entry = {item.path: item for item in result.entries}[empty_residue.resolve()]

    assert entry.classification == 'review'
    assert entry.reason == 'process_references_path'
    assert empty_residue.is_dir()
    assert result.removed_paths == ()
