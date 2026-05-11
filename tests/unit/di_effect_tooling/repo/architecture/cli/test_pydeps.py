"""Tests for the pydeps CLI runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.architecture.cli.pydeps as module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.command_kernel import assert_main_delegates_to_run_app
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_run_command_dispatches_local_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    monkeypatch.setattr(
        module,
        'run_local_prepared_command',
        lambda command_locals, **kwargs: (
            captured.update(
                {
                    'command_locals': dict(command_locals),
                    'kwargs': dict(kwargs),
                }
            )
            or 5
        ),
    )

    exit_code = module.run_command(
        ctx=TestNamespace(args=[]),
        targets=['di_effect_demo'],
        dot_output=Path('var/pydeps.dot'),
        no_output=True,
        no_show=True,
        pylib=False,
        max_bacon=None,
        max_module_depth=None,
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
    )

    assert exit_code == 5
    assert captured['command_locals']['targets'] == ['di_effect_demo']
    assert captured['kwargs']['runner'] is module.run
    assert 'script_path' not in captured['kwargs']


def test_main_delegates_to_run_app(monkeypatch: pytest.MonkeyPatch) -> None:
    assert_main_delegates_to_run_app(monkeypatch, module)


def test_run_emits_dot_output(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    captured = {}

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'run_pydeps',
        lambda **kwargs: (
            captured.update(kwargs)
            or (
                0,
                tmp_path / 'var' / 'artifacts' / 'diagrams' / 'pydeps' / 'graph.dot',
            )
        ),
    )
    messages = capture_emit_lines(monkeypatch, module)

    exit_code = module.run(
        TestNamespace(
            targets=['packages/di-effect-core/src'],
            dot_output='var/artifacts/diagrams/pydeps/graph.dot',
            no_output=True,
            no_show=True,
            pylib=False,
            max_bacon=None,
            max_module_depth=None,
        )
    )

    assert exit_code == 0
    assert captured == {
        'root': tmp_path,
        'targets': ['packages/di-effect-core/src'],
        'dot_output': tmp_path / 'var' / 'artifacts' / 'diagrams' / 'pydeps' / 'graph.dot',
        'no_output': True,
        'no_show': True,
        'pylib': False,
        'max_bacon': None,
        'max_module_depth': None,
    }
    assert messages == ['Dot: var/artifacts/diagrams/pydeps/graph.dot']
