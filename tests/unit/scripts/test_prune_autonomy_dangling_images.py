"""Tests for scripts.maintenance.prune_autonomy_dangling_images."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from types import SimpleNamespace

import pytest

from scripts.maintenance import prune_autonomy_dangling_images as module
from tests._toml import write_toml_mapping_text_file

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


def test_module_defaults_can_load_profile_override(monkeypatch, tmp_path):
    profile_path = tmp_path / 'prune_autonomy_dangling_images.toml'
    write_toml_mapping_text_file(
        profile_path,
        '\n'.join(
            [
                '[defaults]',
                'mode = "list"',
                'project_name = "di-effect-autonomy-custom"',
                'runtime_image = "di-effect-autonomy-gate:custom"',
                'fail_on_error = true',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_PRUNE_AUTONOMY_DANGLING_IMAGES_PROFILE_PATH', str(profile_path))
    reloaded = importlib.reload(module)
    try:
        assert reloaded._DEFAULTS.mode == 'list'  # noqa: SLF001
        assert reloaded._DEFAULTS.project_name == 'di-effect-autonomy-custom'  # noqa: SLF001
        assert reloaded._DEFAULTS.runtime_image == 'di-effect-autonomy-gate:custom'  # noqa: SLF001
        assert reloaded._DEFAULTS.fail_on_error is True  # noqa: SLF001
    finally:
        monkeypatch.delenv(
            'DI_EFFECT_PRUNE_AUTONOMY_DANGLING_IMAGES_PROFILE_PATH',
            raising=False,
        )
        importlib.reload(reloaded)
