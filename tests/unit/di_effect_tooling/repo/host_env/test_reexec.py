"""Tests for host-env module re-execution helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.host_env.runtime.reexec as module
from tests._namespace import TestNamespace
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_resolve_preferred_python_executable_prefers_canonical_host_env(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.delenv('DI_EFFECT_IN_DOCKER_GATE', raising=False)
    monkeypatch.setattr(
        module,
        'load_host_env_contract',
        lambda root: TestNamespace(manager='pixi', root=root),
    )
    monkeypatch.setattr(
        module,
        'query_env_python_path',
        lambda contract, manager: str(tmp_path / '.pixi' / 'envs' / 'di-effect' / 'bin' / 'python'),
    )

    assert module.resolve_preferred_python_executable(tmp_path) == str(
        tmp_path / '.pixi' / 'envs' / 'di-effect' / 'bin' / 'python'
    )


def test_resolve_preferred_python_executable_prefers_active_interpreter_in_docker_gate(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv('DI_EFFECT_IN_DOCKER_GATE', '1')
    monkeypatch.setattr(
        module,
        'load_host_env_contract',
        lambda _root: (_ for _ in ()).throw(AssertionError('host env should not be queried')),
    )

    assert module.resolve_preferred_python_executable(tmp_path) == module.sys.executable


def test_maybe_reexec_module_in_host_env_runs_module_in_preferred_python(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = {}

    monkeypatch.delenv('DI_EFFECT_TEST_REEXEC', raising=False)
    monkeypatch.setattr(
        module,
        'resolve_preferred_python_executable',
        lambda _root: '/repo/.pixi/python',
    )
    monkeypatch.setattr(module.sys, 'executable', '/usr/bin/python')
    monkeypatch.setattr(
        module,
        'apply_pythonpath',
        lambda *, root: {'PYTHONPATH': str(root / 'packages')},
    )

    def _fake_run(command: object, cwd: object, check: object, env: object) -> object:  # noqa: ANN001
        calls['command'] = list(command)
        calls['cwd'] = cwd
        calls['check'] = check
        calls['env'] = dict(env)
        return command_result()

    monkeypatch.setattr(module, 'run_command', _fake_run)

    assert (
        module.maybe_reexec_module_in_host_env(
            'di_effect_tooling.repo.repo_ontology.cli.generate',
            ('--check',),
            root=tmp_path,
            reexec_env='DI_EFFECT_TEST_REEXEC',
        )
        == 0
    )
    assert calls == {
        'command': [
            '/repo/.pixi/python',
            '-m',
            'di_effect_tooling.repo.repo_ontology.cli.generate',
            '--check',
        ],
        'cwd': str(tmp_path),
        'check': False,
        'env': {
            'PYTHONPATH': str(tmp_path / 'packages'),
            'DI_EFFECT_TEST_REEXEC': '1',
        },
    }
