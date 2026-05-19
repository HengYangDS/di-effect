"""Tests for di_effect_tooling.repo.task_worktree.bootstrap.creation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import patch

import pytest

import di_effect_tooling.repo.task_worktree.bootstrap.creation as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_task_worktree_start_ref_returns_requested_ref_when_present(
    tmp_path: Path,
) -> None:
    with patch.object(module, 'git_ref_exists', return_value=True):
        result = module.resolve_task_worktree_start_ref(
            tmp_path,
            expected_branch='dev',
            requested='custom/base',
        )

    assert result == 'custom/base'


def test_resolve_task_worktree_start_ref_raises_when_requested_ref_missing(
    tmp_path: Path,
) -> None:
    with (
        patch.object(module, 'git_ref_exists', return_value=False),
        pytest.raises(
            RuntimeError,
            match='Requested base ref does not exist',
        ),
    ):
        module.resolve_task_worktree_start_ref(
            tmp_path,
            expected_branch='dev',
            requested='custom/base',
        )


def test_resolve_task_worktree_start_ref_uses_authoritative_integration_ref(
    tmp_path: Path,
) -> None:
    with patch.object(
        module,
        'resolve_authoritative_integration_ref',
        return_value='origin/dev',
    ):
        result = module.resolve_task_worktree_start_ref(
            tmp_path,
            expected_branch='dev',
            requested=None,
        )

    assert result == 'origin/dev'


def test_resolve_task_worktree_start_ref_wraps_authoritative_ref_error(
    tmp_path: Path,
) -> None:
    with (
        patch.object(
            module,
            'resolve_authoritative_integration_ref',
            side_effect=RuntimeError('missing ref'),
        ),
        pytest.raises(RuntimeError, match='Unable to resolve task worktree base ref'),
    ):
        module.resolve_task_worktree_start_ref(
            tmp_path,
            expected_branch='dev',
            requested=None,
        )
