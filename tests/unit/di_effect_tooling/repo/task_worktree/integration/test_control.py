"""Tests for di_effect_tooling.repo.task_worktree.integration.control."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import patch

import pytest

import di_effect_tooling.repo.task_worktree.integration.control as module
from di_effect_tooling.repo.task_worktree.linked_checkout.models import (
    LinkedWorktreeBootstrapResult,
)
from di_effect_tooling.repo.task_worktree.primary.status import WorktreeInfo
from tests._mock import mock_call_keyword_args
from tests._mock import mock_call_positional_args
from tests._task_worktree_fixtures import completed
from tests._task_worktree_fixtures import primary_status as status

# ============================================================================
# Tests
# ============================================================================


def test_ensure_integration_worktree_delegates_to_shared_bootstrap_law(tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'
    linked = tmp_path / 'di-effect-integration-dev'
    linked_result = LinkedWorktreeBootstrapResult(
        branch_name='integration/dev',
        worktree_path=linked.resolve(),
        created=False,
        reused_existing=True,
        primary_status=status(primary, primary),
    )

    with patch.object(
        module, 'ensure_linked_worktree', return_value=linked_result
    ) as ensure_linked:
        result = module.ensure_integration_worktree(
            primary,
            current_root=primary,
            expected_primary_branch='dev',
            repair_primary=False,
        )

    kwargs = mock_call_keyword_args(ensure_linked)
    assert kwargs['plan'].worktree_branch == 'integration/dev'
    assert kwargs['plan'].branch_label == 'Integration branch'
    assert kwargs['expected_branch'] == 'dev'
    assert kwargs['repair_primary'] is False
    assert kwargs['plan'].resolve_default_target(primary) == linked
    assert kwargs['runtime'].command_runner is module.run_command
    assert result == module.IntegrationWorktreeBootstrapResult(
        integration_branch='dev',
        worktree_branch='integration/dev',
        worktree_path=linked.resolve(),
        created=False,
        reused_existing=True,
        primary_status=linked_result.primary_status,
    )


def test_ensure_integration_worktree_reuses_existing_active_branch(tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'
    linked = tmp_path / 'di-effect-integration-dev'
    current_status = status(primary, primary)
    worktrees = (
        current_status.primary_worktree,
        WorktreeInfo(
            path=linked,
            head='def456',
            branch='integration/dev',
            is_detached=False,
            is_bare=False,
            is_primary=False,
        ),
    )

    with (
        patch.object(
            module,
            'repair_primary_worktree_branch',
            return_value=current_status,
        ),
        patch.object(
            module,
            'list_git_worktrees',
            return_value=worktrees,
        ),
        patch.object(
            module,
            'repair_integration_branch_upstream',
        ),
    ):
        result = module.ensure_integration_worktree(primary, current_root=primary)

    assert result.created is False
    assert result.reused_existing is True
    assert result.worktree_path == linked.resolve()
    assert result.worktree_branch == 'integration/dev'


def test_ensure_integration_worktree_creates_new_branch_from_authoritative_ref(
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'di-effect'
    target = tmp_path / 'di-effect-integration-dev'
    current_status = status(primary, primary)
    command = ['git', 'worktree', 'add', str(target.resolve()), 'integration/dev']

    with (
        patch.object(
            module,
            'repair_primary_worktree_branch',
            side_effect=[current_status, current_status],
        ),
        patch.object(
            module,
            'list_git_worktrees',
            return_value=(current_status.primary_worktree,),
        ),
        patch.object(
            module,
            'build_integration_worktree_add_command',
            return_value=command,
        ),
        patch.object(
            module,
            'run_command',
            return_value=completed(),
        ) as run_command,
        patch.object(
            module,
            'repair_integration_branch_upstream',
        ) as repair_upstream,
    ):
        result = module.ensure_integration_worktree(
            primary,
            current_root=primary,
            target_path=target,
        )

    assert result.created is True
    assert result.reused_existing is False
    assert result.worktree_path == target.resolve()
    assert mock_call_positional_args(run_command)[0] == command
    repair_upstream.assert_called_once_with(
        primary,
        branch_name='integration/dev',
        expected_branch='dev',
    )


def test_ensure_integration_worktree_rejects_conflicting_existing_target(
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'di-effect'
    linked = tmp_path / 'di-effect-integration-dev'
    other = tmp_path / 'elsewhere'
    current_status = status(primary, primary)
    worktrees = (
        current_status.primary_worktree,
        WorktreeInfo(
            path=linked,
            head='def456',
            branch='integration/dev',
            is_detached=False,
            is_bare=False,
            is_primary=False,
        ),
    )

    with (
        patch.object(
            module,
            'repair_primary_worktree_branch',
            return_value=current_status,
        ),
        patch.object(
            module,
            'list_git_worktrees',
            return_value=worktrees,
        ),
        pytest.raises(RuntimeError, match='refusing conflicting target'),
    ):
        module.ensure_integration_worktree(
            primary,
            current_root=primary,
            target_path=other,
        )


def test_ensure_integration_worktree_uses_evaluate_when_repair_disabled(
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'di-effect'
    target = tmp_path / 'di-effect-integration-dev'
    current_status = status(primary, primary)
    command = ['git', 'worktree', 'add', str(target.resolve()), 'integration/dev']

    with (
        patch.object(module, 'repair_primary_worktree_branch') as repair_primary,
        patch.object(
            module,
            'evaluate_primary_worktree_branch',
            side_effect=[current_status, current_status],
        ) as evaluate_primary,
        patch.object(
            module,
            'list_git_worktrees',
            return_value=(current_status.primary_worktree,),
        ),
        patch.object(
            module,
            'build_integration_worktree_add_command',
            return_value=command,
        ),
        patch.object(
            module,
            'run_command',
            return_value=completed(),
        ) as run_command,
        patch.object(
            module,
            'repair_integration_branch_upstream',
        ),
    ):
        result = module.ensure_integration_worktree(
            primary,
            current_root=primary,
            target_path=target,
            repair_primary=False,
        )

    assert result.created is True
    assert repair_primary.call_count == 0
    assert evaluate_primary.call_count == 2
    assert mock_call_positional_args(run_command)[0] == command


def test_ensure_integration_worktree_raises_when_worktree_add_fails(
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'di-effect'
    target = tmp_path / 'di-effect-integration-dev'
    current_status = status(primary, primary)

    with (
        patch.object(
            module,
            'repair_primary_worktree_branch',
            side_effect=[current_status],
        ),
        patch.object(
            module,
            'list_git_worktrees',
            return_value=(current_status.primary_worktree,),
        ),
        patch.object(
            module,
            'build_integration_worktree_add_command',
            return_value=['git', 'worktree', 'add', str(target.resolve()), 'integration/dev'],
        ),
        patch.object(
            module,
            'run_command',
            return_value=completed(returncode=1, stderr='boom'),
        ),
        pytest.raises(RuntimeError, match='Failed to run git worktree add: boom'),
    ):
        module.ensure_integration_worktree(
            primary,
            current_root=primary,
            target_path=target,
        )
