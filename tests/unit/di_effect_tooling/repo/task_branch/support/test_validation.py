"""Tests for di_effect_tooling.repo.task_branch.support.validation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from subprocess import CompletedProcess
from typing import List

import pytest

import di_effect_tooling.repo.task_branch.support.validation as module

# ============================================================================
# Private Helpers
# ============================================================================


def _completed(*, returncode: int = 0, stdout: str = '', stderr: str = '') -> CompletedProcess:
    return CompletedProcess(args=['git'], returncode=returncode, stdout=stdout, stderr=stderr)


# ============================================================================
# Tests
# ============================================================================


def test_assert_push_remote_exists_raises_when_remote_missing(tmp_path: Path) -> None:
    def _fake_run_git(_root: Path, _args: List[str], *, capture_output: bool) -> CompletedProcess:
        assert capture_output is True
        return _completed(returncode=1, stderr='missing remote')

    with pytest.raises(RuntimeError, match='remote origin is unavailable'):
        module.assert_push_remote_exists(tmp_path, remote_name='origin', run_git_fn=_fake_run_git)


def test_assert_source_branch_exists_raises_when_branch_missing(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match='Task branch does not exist locally'):
        module.assert_source_branch_exists(
            tmp_path,
            'task/demo',
            git_ref_exists_fn=lambda _root, _ref: False,
        )


def test_assert_clean_checkout_raises_when_state_unknown(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match='Unable to determine whether Primary checkout is dirty'):
        module.assert_clean_checkout(
            tmp_path,
            label='Primary checkout',
            git_is_dirty_fn=lambda _root: None,
        )
