"""Tests for di_effect_tooling.repo.task_worktree.integration.branches."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_worktree.integration.branches as module

# ============================================================================
# Tests
# ============================================================================


def test_build_default_integration_worktree_path_uses_primary_root_name(tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'

    result = module.build_default_integration_worktree_path(primary, 'dev')

    assert result == tmp_path / 'di-effect-integration-dev'


def test_normalize_integration_worktree_branch_rejects_release_branch() -> None:
    with pytest.raises(ValueError, match='release branch'):
        module.normalize_integration_worktree_branch_name('master')


def test_normalize_integration_worktree_branch_uses_primary_branch_when_blank(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'primary_integration_branch', lambda: 'dev')
    monkeypatch.setattr(module, 'is_integration_branch', lambda value: value == 'dev')

    assert module.normalize_integration_worktree_branch_name('') == 'integration/dev'


def test_normalize_integration_worktree_branch_accepts_prefixed_branch() -> None:
    assert module.normalize_integration_worktree_branch_name('integration/dev') == 'integration/dev'


def test_normalize_integration_worktree_branch_rejects_nested_suffix() -> None:
    with pytest.raises(ValueError, match='integration/\\* naming'):
        module.normalize_integration_worktree_branch_name('integration/dev/topic')


def test_normalize_integration_worktree_branch_rejects_unconfigured_branch(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'is_integration_branch', lambda _value: False)

    with pytest.raises(ValueError, match='configured integration branch'):
        module.normalize_integration_worktree_branch_name('dev')
