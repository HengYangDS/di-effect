"""Tests for git file listing helpers."""

# ============================================================================
# Imports
# ============================================================================

from typing import List

import pytest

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


def test_git_diff_files(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def fake_git_lines(root: object, args: object) -> List[str]:
        captured['root'] = root
        captured['args'] = args
        return ['packages/demo.py']

    monkeypatch.setattr(git_files, '_git_lines', fake_git_lines)  # noqa: SLF001

    files = git_files.git_diff_files(ROOT, base='base-ref', head='head-ref')

    assert files == ['packages/demo.py']
    assert captured == {
        'root': ROOT,
        'args': ['diff', '--name-only', '--ignore-cr-at-eol', 'base-ref', 'head-ref'],
    }


def test_private_git_lines() -> None:
    lines = git_files._git_lines(ROOT, ['log', '--oneline', '-1'])  # noqa: SLF001
    assert lines is not None
    assert len(lines) >= 1
