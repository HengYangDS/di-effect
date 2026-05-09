"""Tests for git ref helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.git.commands.refs as git_refs
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Test Data
# ============================================================================

ROOT = repo_root()

# ============================================================================
# Tests
# ============================================================================


def test_git_head_branch() -> None:
    branch = git_refs.git_head_branch(ROOT)
    assert isinstance(branch, str)
    assert len(branch) > 0


def test_git_head_sha() -> None:
    sha = git_refs.git_head_sha(ROOT)
    assert isinstance(sha, str)
    assert len(sha) == 40


def test_git_head_sha_short() -> None:
    sha = git_refs.git_head_sha(ROOT, short=True)
    assert isinstance(sha, str)
    assert 7 <= len(sha) <= 12


def test_git_is_dirty() -> None:
    result = git_refs.git_is_dirty(ROOT)
    assert isinstance(result, bool)


def test_git_ref_exists_head() -> None:
    assert git_refs.git_ref_exists(ROOT, 'HEAD') is True


def test_git_ref_exists_nonexistent() -> None:
    assert git_refs.git_ref_exists(ROOT, 'nonexistent_branch_xyz_123') is False


def test_resolve_upstream() -> None:
    result = git_refs.resolve_upstream(ROOT)
    assert isinstance(result, str)


def test_resolve_remote_default_branch() -> None:
    result = git_refs.resolve_remote_default_branch(ROOT)
    assert result is None or isinstance(result, str)


def test_private_run_git_returns_string() -> None:
    result = git_refs._run_git(ROOT, ['status', '--porcelain'])  # noqa: SLF001
    assert isinstance(result, str)


def test_private_git_output() -> None:
    output = git_refs._git_output(ROOT, ['rev-parse', 'HEAD'])  # noqa: SLF001
    assert output is not None
    assert len(output.strip()) == 40
