"""Tests for the act emulation runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.ci.emulation.act as module
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from tests._namespace import TestNamespace
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_build_command_includes_defaults(tmp_path: Path) -> None:
    args = TestNamespace(
        event='push',
        workflow='.github/workflows/ci.yml',
        job='',
        dry_run=False,
        verbose=False,
        actor='',
        pull=False,
        platform_image='ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest',
        extra_args=[],
    )
    command = module.build_command(
        executable='act',
        root=tmp_path,
        args=args,
    )
    assert command[0] == 'act'
    assert command[1] == 'push'
    assert '-W' in command


def test_run_returns_127_when_act_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, 'find_executable', lambda _name: None)
    code = module.run(
        TestNamespace(
            event='push',
            workflow='.github/workflows/ci.yml',
            job='',
            dry_run=False,
            verbose=False,
            actor='',
            pull=False,
            platform_image='ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest',
            extra_args=[],
        )
    )
    assert code == 127


def test_run_executes_with_resolved_act(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    captured = {}
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'find_executable', lambda _name: '/usr/bin/act')

    def _fake_run(command: object, **_kwargs: object) -> object:  # noqa: ANN001
        captured['command'] = list(command)
        return command_result(returncode=3)

    monkeypatch.setattr(module, 'run_command', _fake_run)
    code = module.run(
        TestNamespace(
            event='workflow_dispatch',
            workflow='.github/workflows/ci.yml',
            job='policy',
            dry_run=True,
            verbose=True,
            actor='bot',
            pull=True,
            platform_image='ubuntu-latest=ghcr.io/catthehacker/ubuntu:act-latest',
            extra_args=['--container-architecture', 'linux/amd64'],
        )
    )
    assert code == 3
    assert captured['command'][0] == '/usr/bin/act'
    assert '-j' in captured['command']


def test_normalize_runtime_args_supports_compact_runtime_surface() -> None:
    args = module._normalize_runtime_args(  # noqa: SLF001
        TestNamespace(
            runtime=[
                'dry-run',
                'verbose',
                'pull',
                'actor=bot',
                'platform-image=ubuntu-latest=custom',
            ]
        )
    )

    assert args.dry_run is True
    assert args.verbose is True
    assert args.pull is True
    assert args.actor == 'bot'
    assert args.platform_image == 'ubuntu-latest=custom'


def test_normalize_runtime_args_rejects_conflicting_runtime_tokens() -> None:
    with pytest.raises(typer.BadParameter, match='conflicting runtime setting for pull'):
        module._normalize_runtime_args(  # noqa: SLF001
            TestNamespace(runtime=['pull', 'pull=false'])
        )
