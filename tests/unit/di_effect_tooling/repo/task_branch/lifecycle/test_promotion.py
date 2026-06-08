"""Tests for di_effect_tooling.repo.task_branch.lifecycle.promotion."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

import pytest

import di_effect_tooling.repo.task_branch.lifecycle.promotion as module

# ============================================================================
# Private Helpers
# ============================================================================


def _completed(*, returncode: int = 0, stdout: str = '', stderr: str = '') -> CompletedProcess:
    return CompletedProcess(args=['git'], returncode=returncode, stdout=stdout, stderr=stderr)


# ============================================================================
# Tests
# ============================================================================


def test_promote_release_branch_rejects_missing_release_branch(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match='Release branch is missing locally'):
        module.promote_release_branch(
            tmp_path,
            integration_branch='dev',
            run_git_fn=lambda _root, _args, *, capture_output: _completed(),
            git_ref_exists_fn=lambda _root, _ref: False,
            is_ancestor_fn=lambda _root, *, older, newer: True,
            release_branches=('master',),
        )


def test_promote_release_branch_rejects_non_ancestor_release(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match='fast-forward blocked'):
        module.promote_release_branch(
            tmp_path,
            integration_branch='dev',
            run_git_fn=lambda _root, _args, *, capture_output: _completed(),
            git_ref_exists_fn=lambda _root, _ref: True,
            is_ancestor_fn=lambda _root, *, older, newer: False,
            release_branches=('master',),
        )


def test_push_updated_refs_deduplicates_before_push(tmp_path: Path) -> None:
    calls: list[list[str]] = []

    def _fake_run_git(_root: Path, args: list[str], *, capture_output: bool) -> CompletedProcess:
        assert capture_output is True
        calls.append(list(args))
        return _completed()

    module.push_updated_refs(
        tmp_path,
        remote_name='origin',
        refs=('dev', 'master', 'dev', ''),
        run_git_fn=_fake_run_git,
    )

    assert calls == [['push', 'origin', 'dev', 'master']]


def test_release_branch_name_rejects_blank_policy_token() -> None:
    with (
        patch.object(module, 'BRANCH_PROMOTION_RELEASE_BRANCHES', ('blank',)),
        patch.object(
            module,
            'normalize_branch_name',
            return_value='   ',
        ),
        pytest.raises(RuntimeError, match='resolved to empty'),
    ):
        module.release_branch_name()


def test_is_ancestor_handles_false_and_errors(tmp_path: Path) -> None:
    assert (
        module.is_ancestor(
            tmp_path,
            older='master',
            newer='dev',
            run_git_fn=lambda _root, _args, *, capture_output: _completed(returncode=1),
        )
        is False
    )

    with pytest.raises(RuntimeError, match='Failed to compare refs'):
        module.is_ancestor(
            tmp_path,
            older='master',
            newer='dev',
            run_git_fn=lambda _root, _args, *, capture_output: _completed(
                returncode=2,
                stderr='bad ref',
            ),
        )
