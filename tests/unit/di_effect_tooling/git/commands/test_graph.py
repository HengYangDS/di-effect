"""Tests for git graph helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from subprocess import CompletedProcess
from typing import List

import pytest

import di_effect_tooling.git.commands.graph as module

# ============================================================================
# Private Helpers
# ============================================================================


def _completed(*, returncode: int = 0, stdout: str = '', stderr: str = '') -> CompletedProcess:
    return CompletedProcess(args=['git'], returncode=returncode, stdout=stdout, stderr=stderr)


# ============================================================================
# Tests
# ============================================================================


def test_git_ref_is_landed_accepts_patch_equivalent_history(tmp_path: Path) -> None:
    results = iter(
        [
            _completed(returncode=1),
            _completed(stdout='- abc123 patch\n'),
        ]
    )

    def _run_git(_root: Path, _args: List[str], *, capture_output: bool) -> CompletedProcess:
        assert capture_output is True
        return next(results)

    assert (
        module.git_ref_is_landed(
            tmp_path,
            branch_ref='task/demo',
            target_ref='dev',
            run_git_fn=_run_git,
        )
        is True
    )


def test_git_ref_is_landed_rejects_unique_patch_history(tmp_path: Path) -> None:
    results = iter(
        [
            _completed(returncode=1),
            _completed(stdout='+ abc123 patch\n'),
        ]
    )

    def _run_git(_root: Path, _args: List[str], *, capture_output: bool) -> CompletedProcess:
        assert capture_output is True
        return next(results)

    assert (
        module.git_ref_is_landed(
            tmp_path,
            branch_ref='task/demo',
            target_ref='dev',
            run_git_fn=_run_git,
        )
        is False
    )


def test_git_patch_equivalent_commits_parses_minus_rows(tmp_path: Path) -> None:
    def _run_git(_root: Path, _args: List[str], *, capture_output: bool) -> CompletedProcess:
        assert capture_output is True
        return _completed(stdout='- c1 one\n+ c2 two\n- c3\n')

    assert module.git_patch_equivalent_commits(
        tmp_path,
        upstream='dev',
        head='task/demo',
        run_git_fn=_run_git,
    ) == ('c1', 'c3')


def test_git_is_ancestor_raises_on_unexpected_git_error(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match='Failed to compare refs branch and dev'):
        module.git_is_ancestor(
            tmp_path,
            older='branch',
            newer='dev',
            run_git_fn=lambda _root, _args, *, capture_output: _completed(
                returncode=2,
                stderr='bad ref',
            ),
        )
