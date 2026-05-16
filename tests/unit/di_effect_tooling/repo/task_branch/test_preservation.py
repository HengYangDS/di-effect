"""Tests for task-branch preservation GC."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.task_branch import preservation as module
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _write_task_entry(
    preservation_root: Path,
    *,
    batch: str,
    task: str,
    head: str,
    payload: str,
) -> Path:
    task_dir = preservation_root / batch / task
    write_text_fixture(task_dir / 'branch-head.txt', head + '\n')
    write_text_fixture(task_dir / '{}.bundle'.format(task), payload)
    write_text_fixture(preservation_root / batch / 'README.txt', 'batch\n')
    return task_dir


# ============================================================================
# Tests
# ============================================================================


def test_inspect_preservation_gc_reports_duplicate_task_heads(tmp_path: Path) -> None:
    root = tmp_path / 'repo'
    root.mkdir()
    preservation_root = tmp_path / 'preservation-repo'
    first = _write_task_entry(
        preservation_root,
        batch='branch-cleanup-20260515_010101',
        task='task-demo',
        head='abc123',
        payload='old',
    )
    second = _write_task_entry(
        preservation_root,
        batch='branch-cleanup-20260515_020202',
        task='task-demo',
        head='abc123',
        payload='new',
    )
    unique = _write_task_entry(
        preservation_root,
        batch='branch-cleanup-20260515_030303',
        task='task-other',
        head='def456',
        payload='unique',
    )

    result = module.inspect_preservation_gc(root, preservation_root=preservation_root)

    assert result.present is True
    assert result.batch_count == 3
    assert result.task_entry_count == 3
    assert result.unique_task_head_count == 2
    assert result.duplicate_task_head_group_count == 1
    assert result.duplicate_task_entry_count == 1
    assert result.planned_removals[0].path == first.resolve()
    assert result.planned_removals[0].keep_path == second.resolve()
    assert unique.is_dir()


def test_run_preservation_gc_apply_removes_only_older_duplicates(tmp_path: Path) -> None:
    root = tmp_path / 'repo'
    root.mkdir()
    preservation_root = tmp_path / 'preservation-repo'
    old_duplicate = _write_task_entry(
        preservation_root,
        batch='branch-cleanup-20260515_010101',
        task='task-demo',
        head='abc123',
        payload='old',
    )
    kept_duplicate = _write_task_entry(
        preservation_root,
        batch='branch-cleanup-20260515_020202',
        task='task-demo',
        head='abc123',
        payload='new',
    )
    unique = _write_task_entry(
        preservation_root,
        batch='branch-cleanup-20260515_000000',
        task='task-demo',
        head='different',
        payload='unique',
    )

    result = module.run_preservation_gc(root, preservation_root=preservation_root, apply=True)

    assert old_duplicate.exists() is False
    assert kept_duplicate.is_dir()
    assert unique.is_dir()
    assert len(result.removed_task_dirs) == 1
    assert len(result.removed_empty_batches) == 1
    post_apply = module.inspect_preservation_gc(root, preservation_root=preservation_root)
    assert post_apply.duplicate_task_entry_count == 0


def test_inspect_preservation_gc_handles_missing_root(tmp_path: Path) -> None:
    root = tmp_path / 'repo'
    root.mkdir()

    result = module.inspect_preservation_gc(root, preservation_root=tmp_path / 'missing')

    assert result.present is False
    assert result.batch_count == 0
    assert result.to_dict()['present'] is False
