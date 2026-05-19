"""Tests for di_effect_tooling.repo.task_worktree.primary.repair."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import patch

import pytest

import di_effect_tooling.repo.task_worktree.primary.repair as module
from di_effect_foundation.runtime.attrs import evolve
from tests._mock import mock_call_keyword_args
from tests._mock import mock_call_positional_args
from tests._task_worktree_support import completed
from tests._task_worktree_support import make_linked_checkout
from tests._task_worktree_support import make_primary_checkout
from tests._task_worktree_support import primary_status

# ============================================================================
# Tests
# ============================================================================


def test_repair_primary_worktree_branch_checks_out_local_expected_branch(tmp_path: Path) -> None:
    primary = make_primary_checkout(tmp_path / 'di-effect')
    task = make_linked_checkout(tmp_path / 'di-effect-task-demo')
    drifting = primary_status(
        primary,
        task,
        primary_branch='task/bad',
        current_branch='task/demo',
        primary_matches_expected=False,
    )
    repaired = evolve(
        drifting,
        primary_worktree=evolve(drifting.primary_worktree, branch='dev'),
        primary_matches_expected=True,
    )

    with (
        patch.object(
            module,
            'evaluate_primary_worktree_branch',
            side_effect=[drifting, repaired],
        ),
        patch.object(
            module,
            'build_integration_checkout_args',
            return_value=['checkout', 'dev'],
        ),
        patch.object(
            module,
            'run_command',
            return_value=completed(),
        ) as run_command,
    ):
        result = module.repair_primary_worktree_branch(task, current_root=task)

    assert result.primary_matches_expected is True
    kwargs = mock_call_keyword_args(run_command)
    assert kwargs['cwd'] == primary
    assert kwargs['env'][module.PRIMARY_WORKTREE_AUTOFIX_ENV] == '1'
    assert mock_call_positional_args(run_command)[0] == ['git', 'checkout', 'dev']


def test_repair_primary_worktree_branch_bootstraps_local_branch_from_origin(tmp_path: Path) -> None:
    primary = make_primary_checkout(tmp_path / 'di-effect')
    drifting = primary_status(
        primary,
        primary,
        primary_branch='task/bad',
        current_branch='task/bad',
        primary_matches_expected=False,
    )
    repaired = evolve(
        drifting,
        primary_worktree=evolve(drifting.primary_worktree, branch='dev'),
        current_worktree=evolve(drifting.current_worktree, branch='dev'),
        primary_matches_expected=True,
    )

    with (
        patch.object(
            module,
            'evaluate_primary_worktree_branch',
            side_effect=[drifting, repaired],
        ),
        patch.object(
            module,
            'build_integration_checkout_args',
            return_value=['checkout', '-B', 'dev', 'origin/dev'],
        ),
        patch.object(
            module,
            'run_command',
            return_value=completed(),
        ) as run_command,
    ):
        module.repair_primary_worktree_branch(primary, current_root=primary)

    assert mock_call_positional_args(run_command)[0] == [
        'git',
        'checkout',
        '-B',
        'dev',
        'origin/dev',
    ]


def test_repair_primary_worktree_branch_rejects_dirty_primary(tmp_path: Path) -> None:
    primary = make_primary_checkout(tmp_path / 'di-effect')
    drifting = primary_status(
        primary,
        primary,
        primary_branch='task/bad',
        current_branch='task/bad',
        primary_is_dirty=True,
        primary_matches_expected=False,
    )

    with (
        patch.object(
            module,
            'evaluate_primary_worktree_branch',
            return_value=drifting,
        ),
        pytest.raises(RuntimeError, match='dirty'),
    ):
        module.repair_primary_worktree_branch(primary, current_root=primary)
