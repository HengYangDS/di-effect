"""Tests for di_effect_tooling.repo.task_worktree.integration.creation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import patch

import pytest

import di_effect_tooling.repo.task_worktree.integration.creation as module

# ============================================================================
# Tests
# ============================================================================


def test_build_integration_worktree_add_command_uses_existing_local_branch(
    tmp_path: Path,
) -> None:
    target = tmp_path / 'di-effect-integration-dev'

    with patch.object(module, 'git_ref_exists', return_value=True):
        result = module.build_integration_worktree_add_command(
            tmp_path,
            branch_name='integration/dev',
            target_path=target,
            integration_branch='dev',
        )

    assert result == ['git', 'worktree', 'add', str(target), 'integration/dev']


def test_build_integration_worktree_add_command_creates_new_branch_from_authoritative_ref(
    tmp_path: Path,
) -> None:
    target = tmp_path / 'di-effect-integration-dev'

    with (
        patch.object(module, 'git_ref_exists', return_value=False),
        patch.object(
            module,
            'resolve_authoritative_integration_ref',
            return_value='origin/dev',
        ),
    ):
        result = module.build_integration_worktree_add_command(
            tmp_path,
            branch_name='integration/dev',
            target_path=target,
            integration_branch='dev',
        )

    assert result == [
        'git',
        'worktree',
        'add',
        '--no-track',
        '-b',
        'integration/dev',
        str(target),
        'origin/dev',
    ]


def test_resolve_integration_worktree_start_ref_wraps_runtime_error(
    tmp_path: Path,
) -> None:
    with (
        patch.object(
            module,
            'resolve_authoritative_integration_ref',
            side_effect=RuntimeError('missing ref'),
        ),
        pytest.raises(RuntimeError, match='Unable to resolve integration worktree base ref'),
    ):
        module._resolve_integration_worktree_start_ref(  # noqa: SLF001
            tmp_path,
            integration_branch='dev',
        )
