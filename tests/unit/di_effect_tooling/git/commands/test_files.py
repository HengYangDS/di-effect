"""Tests for git file listing helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.git.commands.files as git_files
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Test Data
# ============================================================================

ROOT = repo_root()

# ============================================================================
# Tests
# ============================================================================


def test_git_ls_files_python() -> None:
    files = git_files.git_ls_files(ROOT, ['packages/'], suffixes=['.py'])
    assert isinstance(files, list)
    assert all(str(path).endswith('.py') for path in files)
    assert len(files) > 0


def test_git_ls_files_with_suffix_filter() -> None:
    files = git_files.git_ls_files(ROOT, ['docs/'], suffixes=['.md'])
    assert isinstance(files, list)
    assert all(str(path).endswith('.md') for path in files)


def test_git_diff_files() -> None:
    files = git_files.git_diff_files(ROOT, base='HEAD~1', head='HEAD')
    assert isinstance(files, list)


def test_private_git_lines() -> None:
    lines = git_files._git_lines(ROOT, ['log', '--oneline', '-1'])  # noqa: SLF001
    assert lines is not None
    assert len(lines) >= 1
