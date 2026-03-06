"""Tests for scripts.maintenance.prune_autonomy_dangling_images."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import pytest

from scripts.maintenance import prune_autonomy_dangling_images as module

# ============================================================================
# Tests
# ============================================================================


def test_run_rejects_invalid_mode() -> None:
    args = SimpleNamespace(
        mode='invalid',
        project_name='demo',
        runtime_image='demo:local',
        fail_on_error=False,
    )
    with pytest.raises(module.typer.BadParameter, match='mode must be one of: list, prune'):
        module._run(args)  # noqa: SLF001


def test_run_returns_zero_when_docker_missing_in_non_strict_mode(monkeypatch) -> None:
    monkeypatch.setattr(module, 'find_executable', lambda _name: '')
    args = SimpleNamespace(
        mode='prune',
        project_name='demo',
        runtime_image='demo:local',
        fail_on_error=False,
    )
    assert module._run(args) == 0  # noqa: SLF001


def test_run_returns_failure_when_docker_missing_in_strict_mode(monkeypatch) -> None:
    monkeypatch.setattr(module, 'find_executable', lambda _name: '')
    args = SimpleNamespace(
        mode='prune',
        project_name='demo',
        runtime_image='demo:local',
        fail_on_error=True,
    )
    assert module._run(args) == 1  # noqa: SLF001


def test_run_list_dispatches_to_list_handler(monkeypatch) -> None:
    calls = {}
    monkeypatch.setattr(module, 'find_executable', lambda _name: '/usr/bin/docker')
    monkeypatch.setattr(
        module,
        '_list_images',
        lambda **kwargs: calls.update(kwargs) or 0,  # noqa: ARG005
    )
    args = SimpleNamespace(
        mode='list',
        project_name=' demo ',
        runtime_image=' demo:local ',
        fail_on_error=True,
    )
    assert module._run(args) == 0  # noqa: SLF001
    assert calls == {
        'project_name': 'demo',
        'runtime_image': 'demo:local',
        'fail_on_error': True,
    }


def test_run_prune_dispatches_to_prune_handler(monkeypatch) -> None:
    calls = {}
    monkeypatch.setattr(module, 'find_executable', lambda _name: '/usr/bin/docker')
    monkeypatch.setattr(
        module,
        '_prune_images',
        lambda **kwargs: calls.update(kwargs) or 0,  # noqa: ARG005
    )
    args = SimpleNamespace(
        mode='prune',
        project_name=' demo ',
        runtime_image='demo:local',
        fail_on_error=True,
    )
    assert module._run(args) == 0  # noqa: SLF001
    assert calls == {
        'project_name': 'demo',
        'fail_on_error': True,
    }
