"""Tests for di_effect_tooling.repo.worktree_runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pytest

import di_effect_tooling.repo.task_worktree as task_module
import di_effect_tooling.repo.worktree_runtime as module

# ============================================================================
# Helpers
# ============================================================================


def _make_primary_checkout(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / '.git').mkdir(parents=True, exist_ok=True)
    return root


def _make_linked_checkout(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / '.git').write_text('gitdir: ../.git/worktrees/demo\n', encoding='utf-8')
    return root


def _completed(*, returncode: int = 0, stdout: str = '', stderr: str = '') -> SimpleNamespace:
    return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


# ============================================================================
# Tests
# ============================================================================


def test_normalize_task_branch_name_accepts_task_prefix() -> None:
    assert module.normalize_task_branch_name('task/demo-branch') == 'task/demo-branch'


def test_normalize_task_branch_name_adds_task_prefix() -> None:
    assert module.normalize_task_branch_name('demo-branch') == 'task/demo-branch'


def test_normalize_task_branch_name_rejects_non_task_slash_prefix() -> None:
    with pytest.raises(ValueError, match='task/\\*'):
        module.normalize_task_branch_name('feature/demo')


def test_build_default_task_worktree_path_uses_primary_root_name(tmp_path: Path) -> None:
    primary = _make_primary_checkout(tmp_path / 'di-effect')

    result = module.build_default_task_worktree_path(primary, 'task/demo-branch')

    assert result == tmp_path / 'di-effect-task-demo-branch'


def test_list_git_worktrees_parses_primary_and_linked_rows(tmp_path: Path) -> None:
    primary = _make_primary_checkout(tmp_path / 'di-effect')
    task = _make_linked_checkout(tmp_path / 'di-effect-task-demo')
    payload = '\n'.join(
        [
            'worktree {0}'.format(primary.as_posix()),
            'HEAD abc123',
            'branch refs/heads/dev',
            '',
            'worktree {0}'.format(task.as_posix()),
            'HEAD def456',
            'branch refs/heads/task/demo',
            '',
        ]
    )

    with patch.object(module, 'run_command', return_value=_completed(stdout=payload)):
        result = module.list_git_worktrees(primary)

    assert result[0].path == primary.resolve()
    assert result[0].branch == 'dev'
    assert result[0].is_primary is True
    assert result[1].path == task.resolve()
    assert result[1].branch == 'task/demo'
    assert result[1].is_primary is False


def test_list_git_worktrees_marks_prunable_rows(tmp_path: Path) -> None:
    primary = _make_primary_checkout(tmp_path / 'di-effect')
    task = tmp_path / 'di-effect-task-demo'
    payload = '\n'.join(
        [
            'worktree {0}'.format(primary.as_posix()),
            'HEAD abc123',
            'branch refs/heads/dev',
            '',
            'worktree {0}'.format(task.as_posix()),
            'HEAD def456',
            'branch refs/heads/task/demo',
            'prunable gitdir file points to non-existent location',
            '',
        ]
    )

    with patch.object(module, 'run_command', return_value=_completed(stdout=payload)):
        result = module.list_git_worktrees(primary)

    assert result[1].path == task.resolve()
    assert result[1].branch == 'task/demo'
    assert result[1].is_prunable is True
    assert result[1].prunable_reason == 'gitdir file points to non-existent location'


def test_evaluate_primary_worktree_branch_uses_first_primary_entry(tmp_path: Path) -> None:
    primary = _make_primary_checkout(tmp_path / 'di-effect')
    task = _make_linked_checkout(tmp_path / 'di-effect-task-demo')
    worktrees = (
        module.WorktreeInfo(
            path=primary,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        module.WorktreeInfo(
            path=task,
            head='def456',
            branch='task/demo',
            is_detached=False,
            is_bare=False,
            is_primary=False,
        ),
    )

    with patch.object(module, 'list_git_worktrees', return_value=worktrees), patch.object(
        module, 'git_is_dirty', return_value=False
    ):
        status = module.evaluate_primary_worktree_branch(
            task,
            current_root=task,
            expected_branch='dev',
        )

    assert status.primary_worktree.path == primary
    assert status.current_worktree.path == task
    assert status.primary_is_current is False
    assert status.primary_matches_expected is True


def test_repair_primary_worktree_branch_checks_out_local_expected_branch(tmp_path: Path) -> None:
    primary = _make_primary_checkout(tmp_path / 'di-effect')
    task = _make_linked_checkout(tmp_path / 'di-effect-task-demo')
    drifting = module.PrimaryWorktreeStatus(
        current_root=task,
        expected_branch='dev',
        primary_worktree=module.WorktreeInfo(
            path=primary,
            head='abc123',
            branch='task/bad',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        current_worktree=module.WorktreeInfo(
            path=task,
            head='def456',
            branch='task/demo',
            is_detached=False,
            is_bare=False,
            is_primary=False,
        ),
        primary_is_current=False,
        primary_is_dirty=False,
        primary_matches_expected=False,
    )
    repaired = drifting._replace(
        primary_worktree=drifting.primary_worktree._replace(branch='dev'),
        primary_matches_expected=True,
    )

    with patch.object(
        module,
        'evaluate_primary_worktree_branch',
        side_effect=[drifting, repaired],
    ), patch.object(
        module,
        'build_integration_checkout_args',
        return_value=['checkout', 'dev'],
    ), patch.object(
        module,
        'run_command',
        return_value=_completed(),
    ) as run_command:
        result = module.repair_primary_worktree_branch(task, current_root=task)

    assert result.primary_matches_expected is True
    assert run_command.call_args.kwargs['cwd'] == primary
    assert run_command.call_args.kwargs['env'][module.PRIMARY_WORKTREE_AUTOFIX_ENV] == '1'
    assert run_command.call_args.args[0] == ['git', 'checkout', 'dev']


def test_repair_primary_worktree_branch_bootstraps_local_branch_from_origin(tmp_path: Path) -> None:
    primary = _make_primary_checkout(tmp_path / 'di-effect')
    drifting = module.PrimaryWorktreeStatus(
        current_root=primary,
        expected_branch='dev',
        primary_worktree=module.WorktreeInfo(
            path=primary,
            head='abc123',
            branch='task/bad',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        current_worktree=module.WorktreeInfo(
            path=primary,
            head='abc123',
            branch='task/bad',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        primary_is_current=True,
        primary_is_dirty=False,
        primary_matches_expected=False,
    )
    repaired = drifting._replace(
        primary_worktree=drifting.primary_worktree._replace(branch='dev'),
        current_worktree=drifting.current_worktree._replace(branch='dev'),
        primary_matches_expected=True,
    )

    with patch.object(
        module,
        'evaluate_primary_worktree_branch',
        side_effect=[drifting, repaired],
    ), patch.object(
        module,
        'build_integration_checkout_args',
        return_value=['checkout', '-B', 'dev', 'origin/dev'],
    ), patch.object(
        module,
        'run_command',
        return_value=_completed(),
    ) as run_command:
        module.repair_primary_worktree_branch(primary, current_root=primary)

    assert run_command.call_args.args[0] == ['git', 'checkout', '-B', 'dev', 'origin/dev']


def test_repair_primary_worktree_branch_rejects_dirty_primary(tmp_path: Path) -> None:
    primary = _make_primary_checkout(tmp_path / 'di-effect')
    drifting = module.PrimaryWorktreeStatus(
        current_root=primary,
        expected_branch='dev',
        primary_worktree=module.WorktreeInfo(
            path=primary,
            head='abc123',
            branch='task/bad',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        current_worktree=module.WorktreeInfo(
            path=primary,
            head='abc123',
            branch='task/bad',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        primary_is_current=True,
        primary_is_dirty=True,
        primary_matches_expected=False,
    )

    with patch.object(
        module, 'evaluate_primary_worktree_branch', return_value=drifting
    ), pytest.raises(
        RuntimeError,
        match='dirty',
    ):
        module.repair_primary_worktree_branch(primary, current_root=primary)


def test_ensure_task_worktree_reuses_existing_active_branch(tmp_path: Path) -> None:
    primary = _make_primary_checkout(tmp_path / 'di-effect')
    linked = _make_linked_checkout(tmp_path / 'di-effect-task-demo')
    status = module.PrimaryWorktreeStatus(
        current_root=primary,
        expected_branch='dev',
        primary_worktree=module.WorktreeInfo(
            path=primary,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        current_worktree=module.WorktreeInfo(
            path=primary,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        primary_is_current=True,
        primary_is_dirty=False,
        primary_matches_expected=True,
    )
    worktrees = (
        status.primary_worktree,
        module.WorktreeInfo(
            path=linked,
            head='def456',
            branch='task/demo',
            is_detached=False,
            is_bare=False,
            is_primary=False,
        ),
    )

    with patch.object(
        task_module, 'repair_primary_worktree_branch', return_value=status
    ), patch.object(
        task_module,
        'list_git_worktrees',
        return_value=worktrees,
    ), patch.object(
        task_module,
        '_repair_task_branch_upstream',
    ):
        result = task_module.ensure_task_worktree(
            primary,
            branch_name='task/demo',
            current_root=primary,
        )

    assert result.created is False
    assert result.reused_existing is True
    assert result.worktree_path == linked.resolve()


def test_ensure_task_worktree_creates_new_branch_from_origin(tmp_path: Path) -> None:
    primary = _make_primary_checkout(tmp_path / 'di-effect')
    target = tmp_path / 'di-effect-task-demo'
    initial_status = module.PrimaryWorktreeStatus(
        current_root=primary,
        expected_branch='dev',
        primary_worktree=module.WorktreeInfo(
            path=primary,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        current_worktree=module.WorktreeInfo(
            path=primary,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        primary_is_current=True,
        primary_is_dirty=False,
        primary_matches_expected=True,
    )
    final_status = initial_status

    with patch.object(
        task_module,
        'repair_primary_worktree_branch',
        side_effect=[initial_status, final_status],
    ), patch.object(
        task_module,
        'list_git_worktrees',
        return_value=(initial_status.primary_worktree,),
    ), patch.object(
        task_module,
        'resolve_authoritative_integration_ref',
        return_value='origin/dev',
    ), patch.object(
        task_module,
        'run_command',
        return_value=_completed(),
    ) as run_command, patch.object(
        task_module,
        '_repair_task_branch_upstream',
    ) as repair_upstream:
        result = task_module.ensure_task_worktree(
            primary,
            branch_name='demo',
            current_root=primary,
            target_path=target,
        )

    assert result.created is True
    assert result.reused_existing is False
    assert result.worktree_path == target.resolve()
    assert run_command.call_args.args[0] == [
        'git',
        'worktree',
        'add',
        '--no-track',
        '-b',
        'task/demo',
        str(target.resolve()),
        'origin/dev',
    ]
    repair_upstream.assert_called_once_with(
        primary,
        branch_name='task/demo',
        expected_branch='dev',
    )


def test_ensure_task_worktree_rejects_conflicting_target_for_active_branch(tmp_path: Path) -> None:
    primary = _make_primary_checkout(tmp_path / 'di-effect')
    linked = _make_linked_checkout(tmp_path / 'di-effect-task-demo')
    status = module.PrimaryWorktreeStatus(
        current_root=primary,
        expected_branch='dev',
        primary_worktree=module.WorktreeInfo(
            path=primary,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        current_worktree=module.WorktreeInfo(
            path=primary,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        primary_is_current=True,
        primary_is_dirty=False,
        primary_matches_expected=True,
    )
    worktrees = (
        status.primary_worktree,
        module.WorktreeInfo(
            path=linked,
            head='def456',
            branch='task/demo',
            is_detached=False,
            is_bare=False,
            is_primary=False,
        ),
    )

    with patch.object(
        task_module, 'repair_primary_worktree_branch', return_value=status
    ), patch.object(
        task_module,
        'list_git_worktrees',
        return_value=worktrees,
    ), patch.object(
        task_module,
        '_repair_task_branch_upstream',
    ), pytest.raises(RuntimeError, match='already checked out'):
        task_module.ensure_task_worktree(
            primary,
            branch_name='task/demo',
            current_root=primary,
            target_path=tmp_path / 'other-target',
        )


def test_ensure_task_worktree_can_skip_primary_repair_for_recovery(tmp_path: Path) -> None:
    primary = _make_primary_checkout(tmp_path / 'di-effect')
    target = tmp_path / 'di-effect-task-recover'
    status = module.PrimaryWorktreeStatus(
        current_root=primary,
        expected_branch='dev',
        primary_worktree=module.WorktreeInfo(
            path=primary,
            head='abc123',
            branch='task/bad',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        current_worktree=module.WorktreeInfo(
            path=primary,
            head='abc123',
            branch='task/bad',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        primary_is_current=True,
        primary_is_dirty=True,
        primary_matches_expected=False,
    )

    with patch.object(
        task_module,
        'evaluate_primary_worktree_branch',
        side_effect=[status, status],
    ), patch.object(
        task_module,
        'list_git_worktrees',
        return_value=(status.primary_worktree,),
    ), patch.object(
        task_module,
        'git_ref_exists',
        return_value=False,
    ), patch.object(
        task_module,
        'resolve_authoritative_integration_ref',
        return_value='origin/dev',
    ), patch.object(
        task_module,
        'run_command',
        return_value=_completed(),
    ) as run_command, patch.object(
        task_module,
        '_repair_task_branch_upstream',
    ) as repair_upstream:
        result = task_module.ensure_task_worktree(
            primary,
            branch_name='recover',
            current_root=primary,
            target_path=target,
            repair_primary=False,
        )

    assert result.created is True
    assert result.worktree_path == target.resolve()
    assert run_command.call_args.args[0] == [
        'git',
        'worktree',
        'add',
        '--no-track',
        '-b',
        'task/recover',
        str(target.resolve()),
        'origin/dev',
    ]
    repair_upstream.assert_called_once_with(
        primary,
        branch_name='task/recover',
        expected_branch='dev',
    )


def test_repair_task_branch_upstream_clears_integration_tracking(tmp_path: Path) -> None:
    primary = _make_primary_checkout(tmp_path / 'di-effect')

    with patch.object(
        task_module,
        'run_command',
        side_effect=[
            _completed(stdout='origin/dev\n'),
            _completed(),
        ],
    ) as run_command:
        task_module._repair_task_branch_upstream(  # noqa: SLF001
            primary,
            branch_name='task/demo',
            expected_branch='dev',
        )

    assert run_command.call_args_list[0].args[0] == [
        'git',
        'for-each-ref',
        '--format=%(upstream:short)',
        'refs/heads/task/demo',
    ]
    assert run_command.call_args_list[1].args[0] == [
        'git',
        'branch',
        '--unset-upstream',
        'task/demo',
    ]


def test_repair_task_branch_upstream_keeps_non_integration_tracking(tmp_path: Path) -> None:
    primary = _make_primary_checkout(tmp_path / 'di-effect')

    with patch.object(
        task_module,
        'run_command',
        return_value=_completed(stdout='origin/task/demo\n'),
    ) as run_command:
        task_module._repair_task_branch_upstream(  # noqa: SLF001
            primary,
            branch_name='task/demo',
            expected_branch='dev',
        )

    assert run_command.call_count == 1
