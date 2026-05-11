"""Tests for di_effect_tooling.repo.task_worktree.post_create.launcher."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.repo.task_worktree.post_create.launcher as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_pycharm_launcher_prefers_explicit_option(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, 'find_executable', lambda name: name if name == 'custom' else None)

    assert module.resolve_pycharm_launcher('custom') == 'custom'


def test_resolve_pycharm_launcher_uses_env_when_option_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'find_executable', lambda _name: None)
    monkeypatch.setattr(module, '_iter_windows_launcher_paths', lambda: ())
    monkeypatch.setenv('DI_EFFECT_PYCHARM_LAUNCHER', 'env-launcher')
    monkeypatch.setattr(
        module,
        '_resolve_launcher_token',
        lambda raw: 'resolved-env-launcher' if raw == 'env-launcher' else None,
    )

    assert module.resolve_pycharm_launcher(None) == 'resolved-env-launcher'
