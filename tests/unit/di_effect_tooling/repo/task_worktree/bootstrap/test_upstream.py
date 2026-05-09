"""Tests for di_effect_tooling.repo.task_worktree.bootstrap.upstream."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from unittest.mock import patch

import di_effect_tooling.repo.task_worktree.bootstrap.upstream as module

# ============================================================================
# Tests
# ============================================================================


def test_repair_task_branch_upstream_delegates_to_shared_support(tmp_path: Path) -> None:
    with patch.object(module, 'clear_branch_upstream_if_matches') as clear_upstream:
        module.repair_task_branch_upstream(
            tmp_path,
            branch_name='task/demo',
            expected_branch='dev',
        )

    clear_upstream.assert_called_once_with(
        tmp_path,
        branch_name='task/demo',
        expected_branch='dev',
        failure_label='task branch upstream',
        command_runner=module.run_command,
    )
