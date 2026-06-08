"""Tests for di_effect_tooling.repo.task_worktree.bootstrap.control."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import patch

import di_effect_tooling.repo.task_worktree.bootstrap.control as module
from di_effect_tooling.repo.task_worktree.bootstrap.control import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.task_worktree.linked_checkout.models import (
    LinkedWorktreeBootstrapResult,
)
from tests._mock import mock_call_keyword_args
from tests._task_worktree_fixtures import make_primary_checkout
from tests._task_worktree_fixtures import primary_status

# ============================================================================
# Tests
# ============================================================================


def test_ensure_task_worktree_delegates_to_shared_bootstrap_law(tmp_path: Path) -> None:
    primary = make_primary_checkout(tmp_path / 'di-effect')
    linked = tmp_path / 'di-effect-task-demo'
    linked_result = LinkedWorktreeBootstrapResult(
        branch_name='task/demo',
        worktree_path=linked.resolve(),
        created=False,
        reused_existing=True,
        primary_status=primary_status(primary, primary),
    )

    with patch.object(
        module, 'ensure_linked_worktree', return_value=linked_result
    ) as ensure_linked:
        result = module.ensure_task_worktree(
            primary,
            branch_name='demo',
            current_root=primary,
            expected_primary_branch='dev',
            repair_primary=False,
        )

    kwargs = mock_call_keyword_args(ensure_linked)
    assert kwargs['plan'].worktree_branch == 'task/demo'
    assert kwargs['plan'].branch_label == 'Task branch'
    assert kwargs['expected_branch'] == 'dev'
    assert kwargs['repair_primary'] is False
    assert kwargs['plan'].resolve_default_target(primary) == linked
    assert kwargs['runtime'].command_runner is module.run_command
    assert result == TaskWorktreeBootstrapResult(
        task_branch='task/demo',
        worktree_path=linked.resolve(),
        created=False,
        reused_existing=True,
        primary_status=linked_result.primary_status,
    )


def test_ensure_task_worktree_builds_add_command_with_requested_base_ref(
    tmp_path: Path,
) -> None:
    primary = make_primary_checkout(tmp_path / 'di-effect')
    target = tmp_path / 'di-effect-task-demo'
    linked_result = LinkedWorktreeBootstrapResult(
        branch_name='task/demo',
        worktree_path=target.resolve(),
        created=True,
        reused_existing=False,
        primary_status=primary_status(primary, primary),
    )

    with (
        patch.object(module, 'ensure_linked_worktree', return_value=linked_result) as ensure_linked,
        patch.object(
            module,
            'build_worktree_add_command',
            return_value=['git', 'worktree', 'add'],
        ) as build_add_command,
        patch.object(
            module,
            'resolve_task_worktree_start_ref',
            return_value='origin/dev',
        ) as resolve_start_ref,
    ):
        module.ensure_task_worktree(
            primary,
            branch_name='demo',
            current_root=primary,
            target_path=target,
            base_ref='custom/base',
        )

        build_add = mock_call_keyword_args(ensure_linked)['plan'].build_add_command
        command = build_add(primary, target, 'dev')
        resolve_start = mock_call_keyword_args(build_add_command)['resolve_start_ref']
        start_ref = resolve_start(primary)

    assert command == ['git', 'worktree', 'add']
    assert start_ref == 'origin/dev'
    resolve_start_ref.assert_called_once_with(
        primary,
        expected_branch='dev',
        requested='custom/base',
    )
    build_add_kwargs = mock_call_keyword_args(build_add_command)
    assert build_add_kwargs['branch_name'] == 'task/demo'
    assert build_add_kwargs['target_path'] == target
